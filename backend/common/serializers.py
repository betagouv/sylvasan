from rest_framework import serializers

from common.models import Commune


class CommuneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Commune
        fields = ("code_insee", "nom", "dep")
