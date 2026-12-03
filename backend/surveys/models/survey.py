from django.contrib.auth import get_user_model
from django.contrib.postgres.fields import ArrayField
from django.core.exceptions import ValidationError
from django.db import models

from common.behaviours import Deactivable, DeactivableQuerySet, Historisable, TimeStampable
from organisations.models import Organisation, Pole

from surveys.surveytype import SurveyType

from .campaign import Campaign


class Survey(TimeStampable, Deactivable, Historisable):
    class Meta:
        verbose_name = "enquête"

    objects = DeactivableQuerySet.as_manager()

    is_published = models.BooleanField(default=True, verbose_name="Publiée ?")

    organisation = models.ForeignKey(
        Organisation, related_name="surveys", on_delete=models.SET_NULL, null=True, blank=True
    )
    pole = models.ForeignKey(Pole, related_name="surveys", on_delete=models.SET_NULL, null=True, blank=True)

    title = models.CharField("titre")
    json_schema = models.JSONField(verbose_name="schéma JSON", null=True, blank=True)

    created_by = models.ForeignKey(
        get_user_model(),
        verbose_name="créateur ou créatrice",
        related_name="created_surveys",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    survey_type = models.CharField(choices=SurveyType, default=SurveyType.SELF_CONTAINED)

    campaign = models.ForeignKey(Campaign, verbose_name="campagne", on_delete=models.SET_NULL, null=True, blank=True)

    display_fields = ArrayField(
        models.CharField(max_length=100),
        verbose_name="champs à mettre en avant",
        default=list,
        blank=True,
    )

    def __str__(self):
        return self.title

    def clean(self):
        if self.campaign and (self.organisation != self.campaign.organisation or self.pole != self.campaign.pole):
            raise ValidationError("La campagne doit appartenir à la même organisation/pôle que l'enquête.")
        if self.pole and self.organisation and self.pole.organisation != self.organisation:
            raise ValidationError("Le pôle doit appartenir à l'organisation de l'enquête.")
