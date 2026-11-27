from rest_framework import serializers

from surveys.models import PlacetteSurvey


class PlacetteSurveySerializer(serializers.ModelSerializer):
    organisation_name = serializers.CharField(source="organisation.name", allow_null=True)
    pole_name = serializers.CharField(source="pole.name", allow_null=True)

    class Meta:
        model = PlacetteSurvey
        fields = (
            "id",
            "title",
            "organisation",
            "pole",
            "organisation_name",
            "pole_name",
            "is_published",
            "is_active",
            "dsf_dispositif_id",
            "creation_date",
            "modification_date",
        )
