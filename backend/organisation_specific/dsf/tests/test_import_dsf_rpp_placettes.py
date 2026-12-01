from io import StringIO
from unittest.mock import MagicMock, patch

from django.conf import settings
from django.test import TestCase, override_settings

from organisations.factories import OrganisationFactory, PoleFactory
from surveys.factories import PlacetteSurveyFactory, VocabularySetFactory
from surveys.models import Placette
from users.factories import UserFactory

from organisation_specific.dsf.management.commands.import_dsf_rpp_placettes import Command

# Fausse entrée DATABASES avec dsf_ref pour débloquer la garde du début de commande
DATABASES_WITH_DSF_REF = {**settings.DATABASES, "dsf_ref": {"ENGINE": "django.db.backends.postgresql"}}

# Ligne DSF type (correspond à l'ordre de COLUMNS dans la commande)
# (code_placette, id_localisation, code_co, echelon, actif, lat, lon,
#  code_insee_user, topo, expoliz, annee_plant, code_essence, code_essence2, long_lisiere)
SAMPLE_ROW = ("PP32191", 77754, "32O02", "T", True, 43.80928, -0.06536, "40001", "2", "6", "2024", "871", None, None)
SAMPLE_ROW_INACTIVE = (
    "PP05081",
    35920,
    "04O03",
    "A",
    False,
    44.12345,
    1.23456,
    None,
    "1",
    "5",
    None,
    "880",
    "000",
    None,
)
SAMPLE_ROW_NO_COORDS = ("PP99999", 99999, None, "O", True, None, None, None, "3", "7", None, "871", None, None)


def _make_command():
    """Instancie la commande avec stdout/stderr/style mockés."""
    cmd = Command()
    cmd.stdout = StringIO()
    cmd.stderr = StringIO()
    cmd.style = MagicMock()
    cmd.style.SUCCESS = lambda x: x
    cmd.style.WARNING = lambda x: x
    cmd.style.ERROR = lambda x: x
    return cmd


def _mock_connections(rows):
    """Retourne un mock de connections renvoyant *rows* depuis fetchall."""
    mock_cursor = MagicMock()
    mock_cursor.__enter__ = lambda s: mock_cursor
    mock_cursor.__exit__ = MagicMock(return_value=False)
    mock_cursor.fetchall.return_value = rows
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    mock_connections = MagicMock()
    mock_connections.__getitem__.return_value = mock_conn
    return mock_connections


@override_settings(DATABASES=DATABASES_WITH_DSF_REF)
@patch("organisation_specific.dsf.management.commands.import_dsf_rpp_placettes.connections")
class ImportDsfRppPlacettesTest(TestCase):
    def test_cree_placette_depuis_ligne_dsf(self, mock_conns):
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW])["dsf_ref"]

        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=None)

        self.assertEqual(Placette.objects.count(), 1)
        p = Placette.objects.get()
        self.assertEqual(p.code, "PP32191")
        self.assertEqual(p.dsf_id_localisation, 77754)
        self.assertAlmostEqual(p.lat, 43.80928)
        self.assertAlmostEqual(p.lon, -0.06536)
        self.assertTrue(p.is_active)
        self.assertEqual(p.characteristics["topo"], "2")
        self.assertEqual(p.characteristics["code_essence"], "871")
        self.assertIsNone(p.characteristics["code_essence2"])

    def test_update_or_create_idempotent(self, mock_conns):
        """Un deuxième import met à jour la placette sans en créer une nouvelle."""
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW])["dsf_ref"]
        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=None)
        cmd.handle(dry_run=False, survey_id=None)

        self.assertEqual(Placette.objects.count(), 1)

    def test_placette_inactive_importee_comme_inactive(self, mock_conns):
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW_INACTIVE])["dsf_ref"]

        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=None)

        p = Placette.objects.get()
        self.assertFalse(p.is_active)

    def test_ligne_sans_coordonnees_ignoree(self, mock_conns):
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW_NO_COORDS])["dsf_ref"]

        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=None)

        self.assertEqual(Placette.objects.count(), 0)
        self.assertIn("1 ignorée(s)", cmd.stdout.getvalue())

    def test_pole_assigne_depuis_echelon(self, mock_conns):
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW])["dsf_ref"]
        org = OrganisationFactory()
        pole_t = PoleFactory(organisation=org, dsf_code="T")

        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=None)

        p = Placette.objects.get()
        self.assertEqual(p.pole, pole_t)

    def test_pole_null_si_echelon_inconnu(self, mock_conns):
        """Un échelon absent de la base Sylvasan laisse pole=None sans erreur."""
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW])["dsf_ref"]
        # On ne crée pas de Pole pour l'échelon "T"

        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=None)

        p = Placette.objects.get()
        self.assertIsNone(p.pole)

    def test_created_by_assigne_depuis_code_co(self, mock_conns):
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW])["dsf_ref"]
        user = UserFactory(external_id="32O02")

        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=None)

        p = Placette.objects.get()
        self.assertEqual(p.created_by, user)

    def test_created_by_null_si_code_co_absent(self, mock_conns):
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW_NO_COORDS])["dsf_ref"]
        # SAMPLE_ROW_NO_COORDS a code_co=None et sera ignorée (pas de coords),
        # donc on teste avec une ligne sans code_co mais avec coords
        row_sans_co = ("PP11111", 11111, None, "O", True, 47.5, 1.5, None, "1", "5", None, "871", None, None)
        mock_conns.__getitem__.return_value = _mock_connections([row_sans_co])["dsf_ref"]

        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=None)

        p = Placette.objects.get()
        self.assertIsNone(p.created_by)

    def test_created_by_ajoute_aux_accessors_a_la_creation(self, mock_conns):
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW])["dsf_ref"]
        user = UserFactory(external_id="32O02")

        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=None)

        p = Placette.objects.get()
        self.assertIn(user, p.accessors.all())

    def test_created_by_non_ajoute_aux_accessors_sur_mise_a_jour(self, mock_conns):
        """Sur un re-import, les accessors existants ne sont pas modifiés."""
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW])["dsf_ref"]
        user = UserFactory(external_id="32O02")
        autre_user = UserFactory()

        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=None)

        p = Placette.objects.get()
        p.accessors.add(autre_user)
        p.accessors.remove(user)  # simule une modification manuelle des accessors

        # Deuxième import : ne doit pas rétablir user dans les accessors
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW])["dsf_ref"]
        cmd2 = _make_command()
        cmd2.handle(dry_run=False, survey_id=None)

        p.refresh_from_db()
        self.assertNotIn(user, p.accessors.all())
        self.assertIn(autre_user, p.accessors.all())

    def test_rattache_au_survey_si_survey_id_fourni(self, mock_conns):
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW])["dsf_ref"]
        survey = PlacetteSurveyFactory()

        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=survey.pk)

        p = Placette.objects.get()
        self.assertEqual(p.survey, survey)

    def test_survey_id_introuvable_sort_sans_creer(self, mock_conns):
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW])["dsf_ref"]

        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=99999)

        self.assertEqual(Placette.objects.count(), 0)
        self.assertIn("99999", cmd.stderr.getvalue())

    def test_dry_run_ne_cree_rien(self, mock_conns):
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW])["dsf_ref"]

        cmd = _make_command()
        cmd.handle(dry_run=True, survey_id=None)

        self.assertEqual(Placette.objects.count(), 0)
        self.assertIn("dry-run", cmd.stdout.getvalue())

    def test_plusieurs_lignes_toutes_importees(self, mock_conns):
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW, SAMPLE_ROW_INACTIVE])["dsf_ref"]

        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=None)

        self.assertEqual(Placette.objects.count(), 2)
        self.assertEqual(Placette.objects.filter(is_active=True).count(), 1)
        self.assertEqual(Placette.objects.filter(is_active=False).count(), 1)


@override_settings(DATABASES=DATABASES_WITH_DSF_REF)
@patch("organisation_specific.dsf.management.commands.import_dsf_rpp_placettes.connections")
class ImportDsfRppPlacettesSchemaTest(TestCase):
    """Tests liés à la génération et à la structure du placette_schema."""

    def setUp(self):
        self.survey = PlacetteSurveyFactory()

    def _handle(self, mock_conns, survey_id=None, force_schema=False, dry_run=False, rows=None):
        if rows is None:
            rows = [SAMPLE_ROW]
        mock_conns.__getitem__.return_value = _mock_connections(rows)["dsf_ref"]
        cmd = _make_command()
        cmd.handle(dry_run=dry_run, survey_id=survey_id, force_schema=force_schema)
        return cmd

    def test_schema_genere_a_la_premiere_importation(self, mock_conns):
        self._handle(mock_conns, survey_id=self.survey.pk)
        self.survey.refresh_from_db()
        self.assertIsNotNone(self.survey.placette_schema)

    def test_schema_non_genere_sans_survey(self, mock_conns):
        self._handle(mock_conns, survey_id=None)
        self.survey.refresh_from_db()
        self.assertIsNone(self.survey.placette_schema)

    def test_schema_non_ecrase_si_deja_present(self, mock_conns):
        schema_original = {"version": "custom", "fields": [], "pages": []}
        self.survey.placette_schema = schema_original
        self.survey.save()

        cmd = self._handle(mock_conns, survey_id=self.survey.pk, force_schema=False)

        self.survey.refresh_from_db()
        self.assertEqual(self.survey.placette_schema, schema_original)
        self.assertIn("déjà présent", cmd.stdout.getvalue())

    def test_force_schema_ecrase_schema_existant(self, mock_conns):
        self.survey.placette_schema = {"version": "custom", "fields": [], "pages": []}
        self.survey.save()

        cmd = self._handle(mock_conns, survey_id=self.survey.pk, force_schema=True)

        self.survey.refresh_from_db()
        self.assertEqual(self.survey.placette_schema["version"], "1.0")
        self.assertIn("régénéré", cmd.stdout.getvalue())

    def test_force_schema_sur_schema_absent_affiche_genere(self, mock_conns):
        # --force-schema sur un survey sans schéma → "généré", pas "régénéré"
        cmd = self._handle(mock_conns, survey_id=self.survey.pk, force_schema=True)
        self.assertIn("généré", cmd.stdout.getvalue())
        self.assertNotIn("régénéré", cmd.stdout.getvalue())

    def test_schema_non_genere_en_dry_run(self, mock_conns):
        self._handle(mock_conns, survey_id=self.survey.pk, dry_run=True)
        self.survey.refresh_from_db()
        self.assertIsNone(self.survey.placette_schema)

    def test_schema_contient_six_champs_dans_le_bon_ordre(self, mock_conns):
        self._handle(mock_conns, survey_id=self.survey.pk)
        self.survey.refresh_from_db()
        field_ids = [f["id"] for f in self.survey.placette_schema["fields"]]
        self.assertEqual(
            field_ids,
            ["topo", "expoliz", "annee_plant", "code_essence", "code_essence2", "long_lisiere"],
        )

    def test_schema_contient_une_page_avec_tous_les_champs(self, mock_conns):
        self._handle(mock_conns, survey_id=self.survey.pk)
        self.survey.refresh_from_db()
        pages = self.survey.placette_schema["pages"]
        self.assertEqual(len(pages), 1)
        self.assertEqual(
            pages[0]["fields"],
            ["topo", "expoliz", "annee_plant", "code_essence", "code_essence2", "long_lisiere"],
        )

    def test_expoliz_est_le_seul_champ_obligatoire(self, mock_conns):
        self._handle(mock_conns, survey_id=self.survey.pk)
        self.survey.refresh_from_db()
        for field in self.survey.placette_schema["fields"]:
            if field["id"] == "expoliz":
                self.assertTrue(field.get("required"), "expoliz devrait être obligatoire")
            else:
                self.assertNotEqual(field.get("required"), True, f"{field['id']} ne devrait pas être obligatoire")

    def test_champs_nominaux_ont_le_bon_vocabulaire(self, mock_conns):
        self._handle(mock_conns, survey_id=self.survey.pk)
        self.survey.refresh_from_db()
        vocabulaires_attendus = {
            "topo": "TOPO",
            "expoliz": "EZD2",
            "code_essence": "ESSDSF",
            "code_essence2": "ESSDSF",
        }
        for field in self.survey.placette_schema["fields"]:
            if field["id"] in vocabulaires_attendus:
                self.assertEqual(field.get("vocabulary"), vocabulaires_attendus[field["id"]])

    def test_champs_continus_sont_de_type_number_entier(self, mock_conns):
        self._handle(mock_conns, survey_id=self.survey.pk)
        self.survey.refresh_from_db()
        for field in self.survey.placette_schema["fields"]:
            if field["id"] in ("annee_plant", "long_lisiere"):
                self.assertEqual(field["type"], "number")
                self.assertEqual(field.get("validation", {}).get("numberType"), "integer")
                self.assertEqual(field.get("ui", {}).get("widget"), "number")


@override_settings(DATABASES=DATABASES_WITH_DSF_REF)
@patch("organisation_specific.dsf.management.commands.import_dsf_rpp_placettes.connections")
class ImportDsfRppPlacettesVocabularyWarningTest(TestCase):
    """Tests liés à l'avertissement sur les vocabulaires manquants."""

    def setUp(self):
        self.survey = PlacetteSurveyFactory()

    def _handle(self, mock_conns):
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW])["dsf_ref"]
        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=self.survey.pk)
        return cmd

    def test_avertissement_si_vocabulaires_absents(self, mock_conns):
        # Aucun VocabularySet créé → les 3 codes (TOPO, EZD2, ESSDSF) sont manquants
        cmd = self._handle(mock_conns)
        self.assertIn("absents", cmd.stderr.getvalue())

    def test_avertissement_liste_les_codes_manquants(self, mock_conns):
        # Seul EZD2 manque
        VocabularySetFactory(code="TOPO")
        VocabularySetFactory(code="ESSDSF")

        cmd = self._handle(mock_conns)
        self.assertIn("EZD2", cmd.stderr.getvalue())
        self.assertNotIn("TOPO", cmd.stderr.getvalue())
        self.assertNotIn("ESSDSF", cmd.stderr.getvalue())

    def test_pas_avertissement_si_tous_vocabulaires_presents(self, mock_conns):
        VocabularySetFactory(code="TOPO")
        VocabularySetFactory(code="EZD2")
        VocabularySetFactory(code="ESSDSF")

        cmd = self._handle(mock_conns)
        self.assertEqual("", cmd.stderr.getvalue())

    def test_avertissement_basé_sur_schema_existant_et_non_sur_constante(self, mock_conns):
        # Le survey a déjà un schéma custom référençant un vocabulaire inconnu.
        # Sans --force-schema, le schéma n'est pas régénéré : l'avertissement doit
        # porter sur le schéma existant (CUSTOM_VOC), pas sur la constante (TOPO/EZD2/ESSDSF).
        self.survey.placette_schema = {
            "version": "1.0",
            "fields": [{"id": "foo", "type": "string", "label": "Foo", "vocabulary": "CUSTOM_VOC"}],
            "pages": [],
        }
        self.survey.save()
        mock_conns.__getitem__.return_value = _mock_connections([SAMPLE_ROW])["dsf_ref"]
        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=self.survey.pk, force_schema=False)

        self.assertIn("CUSTOM_VOC", cmd.stderr.getvalue())
        self.assertNotIn("TOPO", cmd.stderr.getvalue())
        self.assertNotIn("EZD2", cmd.stderr.getvalue())


@override_settings(DATABASES=DATABASES_WITH_DSF_REF)
@patch("organisation_specific.dsf.management.commands.import_dsf_rpp_placettes.connections")
class ImportDsfRppPlacettesCharacteristicsNumeriquesTest(TestCase):
    """Tests liés à la conversion des champs numériques dans characteristics."""

    def _handle(self, mock_conns, row):
        mock_conns.__getitem__.return_value = _mock_connections([row])["dsf_ref"]
        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=None)
        return cmd

    def test_annee_plant_stockee_comme_entier(self, mock_conns):
        # SAMPLE_ROW a annee_plant="2024" (texte retourné par la vue DSF)
        self._handle(mock_conns, SAMPLE_ROW)
        p = Placette.objects.get()
        self.assertEqual(p.characteristics["annee_plant"], 2024)
        self.assertIsInstance(p.characteristics["annee_plant"], int)

    def test_annee_plant_nulle_reste_none(self, mock_conns):
        # SAMPLE_ROW_INACTIVE a annee_plant=None
        self._handle(mock_conns, SAMPLE_ROW_INACTIVE)
        p = Placette.objects.get()
        self.assertIsNone(p.characteristics["annee_plant"])

    def test_long_lisiere_null_reste_none(self, mock_conns):
        # SAMPLE_ROW a long_lisiere=None
        self._handle(mock_conns, SAMPLE_ROW)
        p = Placette.objects.get()
        self.assertIsNone(p.characteristics["long_lisiere"])

    def test_long_lisiere_stockee_comme_entier(self, mock_conns):
        row_avec_lisiere = ("PP11111", 11111, None, "O", True, 47.5, 1.5, None, "1", "5", None, "871", None, "150")
        self._handle(mock_conns, row_avec_lisiere)
        p = Placette.objects.get()
        self.assertEqual(p.characteristics["long_lisiere"], 150)
        self.assertIsInstance(p.characteristics["long_lisiere"], int)

    def test_annee_plant_chaine_vide_traitee_comme_none(self, mock_conns):
        # La vue DSF peut retourner "" au lieu de NULL pour les colonnes VARCHAR vides.
        row_chaine_vide = ("PP22222", 22222, None, "O", True, 47.5, 1.5, None, "1", "5", "", "871", None, "")
        self._handle(mock_conns, row_chaine_vide)
        p = Placette.objects.get()
        self.assertIsNone(p.characteristics["annee_plant"])
        self.assertIsNone(p.characteristics["long_lisiere"])


class ImportDsfRppPlacettesNoDsfrRefTest(TestCase):
    @override_settings(DATABASES={k: v for k, v in settings.DATABASES.items() if k != "dsf_ref"})
    def test_sans_dsf_ref_sort_avec_erreur(self):
        """La commande s'arrête proprement si DSF_REF n'est pas configuré."""
        cmd = _make_command()
        cmd.handle(dry_run=False, survey_id=None)

        self.assertIn("indisponible", cmd.stderr.getvalue())
        self.assertEqual(Placette.objects.count(), 0)
