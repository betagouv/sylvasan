import csv
import pathlib

from django.core.management.base import BaseCommand, CommandError

from common.models import Commune

# Chemin par défaut vers le fichier INSEE livré avec le projet.
DEFAULT_CSV = pathlib.Path(__file__).resolve().parents[4] / "doc" / "files" / "v_commune_2026.csv"


class Command(BaseCommand):
    help = "Importe les communes françaises depuis le fichier COG de l'INSEE (v_commune_*.csv)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--csv",
            dest="csv_path",
            default=str(DEFAULT_CSV),
            help="Chemin vers le fichier CSV de l'INSEE (défaut : doc/files/v_commune_2026.csv)",
        )

    def handle(self, *args, **options):
        csv_path = pathlib.Path(options["csv_path"])
        if not csv_path.exists():
            raise CommandError(f"Fichier introuvable : {csv_path}")

        communes = []
        with csv_path.open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # On n'importe que les communes « ordinaires » — les types COMD
                # (délégées), COMA (associées) et ARM (arrondissements municipaux)
                # sont des sous-entités qui partagent des codes INSEE avec leur commune
                # parente et ne doivent pas figurer dans la liste de référence.
                if row["TYPECOM"] != "COM":
                    continue
                communes.append(
                    Commune(
                        code_insee=row["COM"],
                        nom=row["LIBELLE"],
                        dep=row["DEP"],
                    )
                )

        if not communes:
            self.stderr.write(self.style.WARNING("Aucune commune trouvée dans le fichier."))
            return

        Commune.objects.bulk_create(
            communes,
            update_conflicts=True,
            unique_fields=["code_insee"],
            update_fields=["nom", "dep"],
        )

        self.stdout.write(self.style.SUCCESS(f"{len(communes)} communes importées."))
