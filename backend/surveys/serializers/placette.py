from common.serializers import CommuneSerializer
from rest_framework import serializers

from surveys.models import Placette


class SimplePlacetteSerializer(serializers.ModelSerializer):
    commune = CommuneSerializer(read_only=True)

    class Meta:
        model = Placette
        fields = (
            "id",
            "label",
            "code",
            "lat",
            "lon",
            "created_by",
            "accessors",
            "characteristics",
            "dsf_co_code",
            "commune",
        )

    def get_fields(self):
        # Import différé pour éviter la dépendance circulaire
        # users.serializers.user → surveys.serializers → surveys.serializers.placette
        from users.serializers.user import UserDisplaySerializer

        fields = super().get_fields()
        fields["created_by"] = UserDisplaySerializer(read_only=True)
        fields["accessors"] = UserDisplaySerializer(many=True, read_only=True)
        return fields


class PlacetteMobileSerializer(serializers.ModelSerializer):
    """Représentation légère d'une placette pour le cache mobile hors-ligne."""

    commune = CommuneSerializer(read_only=True)

    class Meta:
        model = Placette
        fields = (
            "id",
            "label",
            "code",
            "lat",
            "lon",
            "characteristics",
            "dsf_co_code",
            "commune",
        )
