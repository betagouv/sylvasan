from organisations.serializers import OrganisationSerializer, PoleSerializer
from rest_framework import serializers

from surveys.models import PlacetteSurvey
from surveys.serializers.placette import SimplePlacetteSerializer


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


class FullPlacetteSurveySerializer(serializers.ModelSerializer):
    organisation = OrganisationSerializer()
    pole = PoleSerializer(allow_null=True)
    placettes = SimplePlacetteSerializer(many=True, read_only=True)

    class Meta:
        model = PlacetteSurvey
        fields = (
            "id",
            "organisation",
            "pole",
            "title",
            "is_published",
            "json_schema",
            "placette_schema",
            "placettes",
        )
        read_only_fields = ("id",)
