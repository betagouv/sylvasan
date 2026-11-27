from rest_framework import serializers

from surveys.models import PlacetteSurvey


class PlacetteSurveySerializer(serializers.ModelSerializer):
    class Meta:
        model = PlacetteSurvey
        fields = (
            "id",
            "title",
            "organisation",
            "pole",
            "is_published",
            "is_active",
            "dsf_dispositif_id",
            "creation_date",
            "modification_date",
        )
