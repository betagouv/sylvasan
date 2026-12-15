from __future__ import annotations

from typing import ClassVar

from organisations.serializers import OrganisationSerializer, PoleSerializer
from rest_framework import serializers

from surveys.models import PlacetteSurvey
from surveys.serializers.placette import PlacetteMobileSerializer


class PlacetteSurveyDisplaySerializer(serializers.ModelSerializer):
    class Meta:
        model = PlacetteSurvey
        fields = ("id", "title")
        read_only_fields = fields


class PlacetteSurveySchemaSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlacetteSurvey
        fields = ("id", "title", "json_schema", "placette_schema")
        read_only_fields = fields


class PlacetteSurveySerializer(serializers.ModelSerializer):
    organisation_name = serializers.CharField(source="organisation.name", read_only=True, default=None)
    pole_name = serializers.CharField(source="pole.name", read_only=True, default=None)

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
            "json_schema",
            "placette_schema",
        )
        extra_kwargs: ClassVar[dict] = {
            "json_schema": {"write_only": True, "required": False},
            "placette_schema": {"write_only": True, "required": False},
        }


class FullPlacetteSurveySerializer(serializers.ModelSerializer):
    organisation = OrganisationSerializer(read_only=True)
    pole = PoleSerializer(allow_null=True, read_only=True)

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
            "dsf_dispositif_id",
            "creation_date",
            "modification_date",
        )
        read_only_fields = (
            "id",
            "title",
            "is_published",
            "json_schema",
            "placette_schema",
            "dsf_dispositif_id",
            "creation_date",
            "modification_date",
        )


class PlacetteSurveyMobileSerializer(serializers.ModelSerializer):
    """Enquête placette avec les placettes accessibles à l'utilisateur, pour le cache mobile hors-ligne."""

    organisation = OrganisationSerializer(read_only=True)
    pole = PoleSerializer(allow_null=True, read_only=True)
    placettes = serializers.SerializerMethodField()

    def get_placettes(self, obj):
        user = self.context["request"].user
        qs = obj.placettes.filter(accessors=user).select_related("commune")
        return PlacetteMobileSerializer(qs, many=True).data

    class Meta:
        model = PlacetteSurvey
        fields = (
            "id",
            "organisation",
            "pole",
            "title",
            "json_schema",
            "placette_schema",
            "dsf_dispositif_id",
            "creation_date",
            "modification_date",
            "placettes",
        )
        read_only_fields = fields
