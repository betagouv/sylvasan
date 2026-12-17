from django.conf import settings
from django.db import models

from common.behaviours import Deactivable, DeactivableQuerySet, Historisable, TimeStampable
from organisations.models import Pole

from .placettesurvey import PlacetteSurvey


class Placette(TimeStampable, Deactivable, Historisable):
    class Meta:
        verbose_name = "placette"

    objects = DeactivableQuerySet.as_manager()

    survey = models.ForeignKey(
        PlacetteSurvey,
        verbose_name="enquête",
        related_name="placettes",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    label = models.CharField("libellé")
    lat = models.FloatField("latitude")
    lon = models.FloatField("longitude")
    characteristics = models.JSONField("caractéristiques", default=dict, blank=True)
    # Identifiants et métadonnées DSF (nullables : placettes créées dans Sylvasan avant import).
    dsf_id_localisation = models.IntegerField("identifiant DSF localisation", null=True, blank=True)
    code = models.CharField("code placette", max_length=50, null=True, blank=True)
    dsf_actif = models.BooleanField("actif DSF", null=True, blank=True)
    dsf_type = models.CharField("type DSF", max_length=20, null=True, blank=True)
    # Code CO DSF issu de l'import : permet de rattacher la placette à un utilisateur dès sa première connexion.
    dsf_co_code = models.CharField("code CO DSF", max_length=50, null=True, blank=True, db_index=True)
    commune = models.ForeignKey(
        "common.Commune",
        verbose_name="commune",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="placettes",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="créateur",
        related_name="created_placettes",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    accessors = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        verbose_name="utilisateurs avec accès",
        related_name="accessible_placettes",
        blank=True,
    )
    pole = models.ForeignKey(
        Pole,
        verbose_name="pôle",
        related_name="placettes",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    def __str__(self):
        return self.label
