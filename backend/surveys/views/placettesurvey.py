from __future__ import annotations

from typing import ClassVar

from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView

from surveys.models import PlacetteSurvey
from surveys.permissions import IsStaff
from surveys.serializers import FullPlacetteSurveySerializer, PlacetteSurveySerializer


class PlacetteSurveyListAPIView(ListCreateAPIView):
    """Liste et création d'enquêtes placettes. Réservé au staff."""

    serializer_class = PlacetteSurveySerializer
    permission_classes: ClassVar[list] = [IsStaff]

    def get_queryset(self):
        return PlacetteSurvey.objects.active().select_related("organisation", "pole").order_by("id")


class PlacetteSurveyRetrieveUpdateDestroyAPIView(RetrieveUpdateDestroyAPIView):
    """Lecture, modification et suppression d'une enquête placette. Réservé au staff."""

    permission_classes: ClassVar[list] = [IsStaff]

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return PlacetteSurveySerializer
        return FullPlacetteSurveySerializer

    def get_queryset(self):
        return PlacetteSurvey.objects.active().select_related("organisation", "pole")

    def perform_destroy(self, instance):
        instance.deactivate()
