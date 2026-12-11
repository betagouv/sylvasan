from organisations.serializers import OrganisationSerializer, PoleSerializer
from rest_framework import serializers

from surveys.models import Survey

from .surveyfollowup import SurveyFollowUpSerializer


class SurveyDisplaySerializer(serializers.ModelSerializer):
    organisation_name = serializers.CharField(source="organisation.name", allow_null=True)
    pole_name = serializers.CharField(source="pole.name", allow_null=True)
    campaign_title = serializers.CharField(source="campaigne.title", allow_null=True)

    class Meta:
        model = Survey
        fields = (
            "id",
            "organisation_name",
            "pole_name",
            "title",
            "campaign_title",
            "creation_date",
            "is_published",
        )
        read_only_fields = fields


class SurveySerializer(serializers.ModelSerializer):
    class Meta:
        model = Survey
        fields = (
            "id",
            "organisation",
            "pole",
            "title",
            "is_published",
            "json_schema",
            "survey_type",
            "campaign",
            "created_by",
        )
        read_only_fields = ("id", "created_by")


class FullSurveySerializer(serializers.ModelSerializer):
    follow_ups = serializers.SerializerMethodField()
    organisation = OrganisationSerializer()
    pole = PoleSerializer(allow_null=True)

    def get_follow_ups(self, obj):
        # Uses the prefetch cache when the queryset was built with
        # Prefetch('follow_ups', queryset=SurveyFollowUp.objects.filter(is_active=True)).
        # Falls back to a direct filter when called without a prefetch (e.g. single retrieve).
        return SurveyFollowUpSerializer(obj.follow_ups.all(), many=True).data

    class Meta:
        model = Survey
        fields = (
            "id",
            "organisation",
            "follow_ups",
            "pole",
            "title",
            "is_published",
            "json_schema",
            "survey_type",
            "campaign",
            "creation_date",
            "created_by",  # TODO : ça devrait être peuplé automatiquement
        )
        read_only_fields = ("id", "creation_date")
