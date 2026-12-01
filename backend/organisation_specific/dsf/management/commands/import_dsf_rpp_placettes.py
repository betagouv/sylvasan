import copy
import logging

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connections

from common.models import Commune
from organisations.models import Pole
from surveys.models import Placette, PlacetteSurvey, VocabularySet
from users.models import User

logger = logging.getLogger(__name__)

# Champs persistants de la placette RPP — sources : metadsf.addonnee + metadsf.abunite.
# Labels normalisés (première lettre majuscule, reste minuscule) avec accents corrigés
# par rapport aux labels DSF tout-majuscule.
PLACETTE_SCHEMA_FIELDS = [
    {
        "id": "topo",
        "type": "string",
        "label": "Position topographique",
        "vocabulary": "TOPO",
        "ui": {"widget": "select"},
    },
    {
        "id": "expoliz",
        "type": "string",
        "label": "Exposition de la lisière",
        "required": True,
        "vocabulary": "EZD2",
        "ui": {"widget": "select"},
    },
    {
        "id": "annee_plant",
        "type": "number",
        "label": "Année de plantation",
        "ui": {"widget": "number"},
        "validation": {"numberType": "integer"},
    },
    {
        "id": "code_essence",
        "type": "string",
        "label": "Essence",
        "vocabulary": "ESSDSF",
        "ui": {"widget": "autocomplete"},
    },
    {
        "id": "code_essence2",
        "type": "string",
        "label": "Essence secondaire",
        "vocabulary": "ESSDSF",
        "ui": {"widget": "autocomplete"},
    },
    {
        "id": "long_lisiere",
        "type": "number",
        "label": "Longueur de lisière",
        "ui": {"widget": "number"},
        "validation": {"numberType": "integer"},
    },
]


def _build_placette_schema() -> dict:
    return {
        "version": "1.0",
        "fields": copy.deepcopy(PLACETTE_SCHEMA_FIELDS),
        "pages": [
            {
                "id": "page_1",
                "title": "Caractéristiques de la placette",
                "fields": [f["id"] for f in PLACETTE_SCHEMA_FIELDS],
            }
        ],
    }


# Ordre des colonnes retournées par RPP_SQL — doit rester synchronisé avec la requête.
COLUMNS = (
    "code_placette",
    "id_localisation",
    "code_co",
    "echelon",
    "actif",
    "lat",
    "lon",
    "code_insee_user",
    "topo",
    "expoliz",
    "annee_plant",
    "code_essence",
    "code_essence2",
    "long_lisiere",
)

RPP_SQL = """
SELECT
    p.code_placette,
    p.id_localisation,
    p.code_co,
    p.echelon,
    p.actif,
    CASE
        WHEN l.lat  IS NOT NULL AND l.long IS NOT NULL
             THEN l.lat
        WHEN l.geom IS NOT NULL
             THEN ST_Y(ST_Transform(l.geom::geometry, 4326))
        WHEN l.code_referentiel = 'LAM93' AND l.x IS NOT NULL AND l.x <> 0
             THEN ST_Y(ST_Transform(ST_SetSRID(ST_MakePoint(l.x, l.y), 2154), 4326))
        WHEN l.code_referentiel = 'LAM' AND l.x IS NOT NULL AND l.x <> 0
             THEN ST_Y(ST_Transform(ST_SetSRID(ST_MakePoint(l.x, l.y), 27572), 4326))
        ELSE NULL
    END AS lat,
    CASE
        WHEN l.lat  IS NOT NULL AND l.long IS NOT NULL
             THEN l.long
        WHEN l.geom IS NOT NULL
             THEN ST_X(ST_Transform(l.geom::geometry, 4326))
        WHEN l.code_referentiel = 'LAM93' AND l.x IS NOT NULL AND l.x <> 0
             THEN ST_X(ST_Transform(ST_SetSRID(ST_MakePoint(l.x, l.y), 2154), 4326))
        WHEN l.code_referentiel = 'LAM' AND l.x IS NOT NULL AND l.x <> 0
             THEN ST_X(ST_Transform(ST_SetSRID(ST_MakePoint(l.x, l.y), 27572), 4326))
        ELSE NULL
    END AS lon,
    NULLIF(trim(l.code_insee_user), '') AS code_insee_user,
    pr.topo,
    pr.expoliz,
    pr.annee_plant,
    pr.code_essence,
    pr.code_essence2,
    pr.long_lisiere
FROM dsffs.placettes p
JOIN dsffs.localisation l ON l.id_localisation = p.id_localisation
JOIN dsffs.placette_rpp pr ON pr.code_placette = p.code_placette
WHERE p.type = 'RPP'
ORDER BY p.code_placette
"""


class Command(BaseCommand):
    help = "Importe les placettes RPP depuis la base de référence DSF (dsffs.placettes, type=RPP)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Affiche les changements sans les appliquer",
        )
        parser.add_argument(
            "--survey-id",
            type=int,
            dest="survey_id",
            help="Identifiant du PlacetteSurvey Sylvasan auquel rattacher les placettes importées",
        )
        parser.add_argument(
            "--force-schema",
            action="store_true",
            dest="force_schema",
            help="Régénère le placette_schema même s'il existe déjà sur l'enquête",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        survey_id = options.get("survey_id")
        force_schema = options.get("force_schema", False)

        if "dsf_ref" not in settings.DATABASES:
            self.stderr.write(
                self.style.ERROR("DSF_REF_DB_HOST non configuré — la base de référence DSF est indisponible.")
            )
            return

        survey = None
        if survey_id is not None:
            try:
                survey = PlacetteSurvey.objects.get(pk=survey_id)
                self.stdout.write(f"Enquête : « {survey.title} » (id={survey.pk})")
            except PlacetteSurvey.DoesNotExist:
                self.stderr.write(self.style.ERROR(f"PlacetteSurvey id={survey_id} introuvable."))
                return

        with connections["dsf_ref"].cursor() as cursor:
            cursor.execute(RPP_SQL)
            rows = cursor.fetchall()

        self.stdout.write(f"{len(rows)} placettes RPP trouvées dans metadsf")

        # Préchargement pour éviter N+1 dans la boucle
        poles_by_dsf_code = {p.dsf_code: p for p in Pole.objects.exclude(dsf_code__isnull=True).exclude(dsf_code="")}
        users_by_external_id = {
            u.external_id: u for u in User.objects.exclude(external_id__isnull=True).exclude(external_id="")
        }
        communes_by_code_insee = {c.code_insee: c for c in Commune.objects.all()}

        totals = {"created": 0, "updated": 0, "skipped_no_coords": 0}

        for row in rows:
            r = dict(zip(COLUMNS, row))

            if r["lat"] is None or r["lon"] is None:
                logger.warning("Coordonnées manquantes pour %s — ignorée", r["code_placette"])
                totals["skipped_no_coords"] += 1
                continue

            pole = poles_by_dsf_code.get(r["echelon"])
            created_by = users_by_external_id.get(r["code_co"]) if r["code_co"] else None
            commune = communes_by_code_insee.get(r["code_insee_user"]) if r["code_insee_user"] else None
            if r["code_insee_user"] and commune is None:
                logger.warning(
                    "Commune introuvable pour %s (code INSEE %s) — import_communes non exécuté ?",
                    r["code_placette"],
                    r["code_insee_user"],
                )

            characteristics = {
                "topo": r["topo"],
                "expoliz": r["expoliz"],
                "annee_plant": int(r["annee_plant"]) if r["annee_plant"] not in (None, "") else None,
                "code_essence": r["code_essence"],
                "code_essence2": r["code_essence2"],
                "long_lisiere": int(r["long_lisiere"]) if r["long_lisiere"] not in (None, "") else None,
            }

            if dry_run:
                exists = Placette.objects.filter(dsf_id_localisation=r["id_localisation"]).exists()
                action = "MIS À JOUR" if exists else "CRÉE"
                self.stdout.write(
                    f"  [{action}] {r['code_placette']} — "
                    f"lat={r['lat']:.5f}, lon={r['lon']:.5f}, "
                    f"pôle={r['echelon'] or '—'}, actif={r['actif']}"
                )
                continue

            defaults = {
                "code": r["code_placette"],
                "label": r["code_placette"],
                "lat": r["lat"],
                "lon": r["lon"],
                "dsf_actif": bool(r["actif"]),
                "dsf_type": "RPP",
                "is_active": bool(r["actif"]),
                "characteristics": characteristics,
                "pole": pole,
                "dsf_co_code": r["code_co"] or None,
                "commune": commune,
                # created_by exclus des defaults : on ne l'écrase pas lors des ré-imports.
            }
            if survey is not None:
                defaults["survey"] = survey

            # La clé combine dsf_id_localisation + survey quand un protocole est fourni,
            # pour permettre à la même localisation DSF d'exister dans plusieurs protocoles.
            lookup = {"dsf_id_localisation": r["id_localisation"]}
            if survey is not None:
                lookup["survey"] = survey

            try:
                placette, created = Placette.objects.update_or_create(
                    **lookup,
                    defaults=defaults,
                )
            except Placette.MultipleObjectsReturned:
                logger.error(
                    "Plusieurs placettes partagent dsf_id_localisation=%s — ignorée",
                    r["id_localisation"],
                )
                continue

            if created:
                totals["created"] += 1
                if created_by is not None:
                    placette.created_by = created_by
                    placette.save(update_fields=["created_by"])
                    placette.accessors.add(created_by)
            else:
                totals["updated"] += 1

        if dry_run:
            self.stdout.write(self.style.WARNING("[dry-run] Aucune modification appliquée"))
            return

        self.stdout.write(
            self.style.SUCCESS(
                f"Import terminé : {totals['created']} créée(s), "
                f"{totals['updated']} mise(s) à jour, "
                f"{totals['skipped_no_coords']} ignorée(s) (coordonnées manquantes)"
            )
        )

        if survey is not None:
            self._update_placette_schema(survey, force_schema)
            if survey.placette_schema:
                self._warn_missing_vocabularies(survey.placette_schema)

    def _update_placette_schema(self, survey: PlacetteSurvey, force: bool) -> None:
        if survey.placette_schema is not None and not force:
            self.stdout.write("Schéma placette déjà présent — utilisez --force-schema pour le régénérer.")
            return
        had_schema = survey.placette_schema is not None
        survey.placette_schema = _build_placette_schema()
        survey.save(update_fields=["placette_schema"])
        verb = "régénéré" if had_schema else "généré"
        self.stdout.write(self.style.SUCCESS(f"Schéma placette {verb} pour « {survey.title} »."))

    def _warn_missing_vocabularies(self, schema: dict) -> None:
        vocab_codes = {f["vocabulary"] for f in schema.get("fields", []) if "vocabulary" in f}
        existing = set(VocabularySet.objects.filter(code__in=vocab_codes).values_list("code", flat=True))
        missing = sorted(vocab_codes - existing)
        if missing:
            self.stderr.write(
                self.style.WARNING("Vocabulaires référencés dans le schéma placette mais absents de Sylvasan :")
            )
            for code in missing:
                self.stderr.write(self.style.WARNING(f"  - {code}"))
            self.stderr.write(self.style.WARNING("Lancez la synchronisation des vocabulaires DSF pour les importer."))
