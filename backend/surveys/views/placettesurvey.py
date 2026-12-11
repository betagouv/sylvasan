from __future__ import annotations

from typing import ClassVar

from rest_framework.generics import ListAPIView, ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAuthenticated

from surveys.models import PlacetteSurvey
from surveys.permissions import IsStaff
from surveys.serializers import FullPlacetteSurveySerializer, PlacetteSurveyMobileSerializer, PlacetteSurveySerializer


class PlacetteSurveyListAPIView(ListCreateAPIView):
    """Liste et création d'enquêtes placettes. Réservé au staff."""

    serializer_class = PlacetteSurveySerializer
    permission_classes: ClassVar[list] = [IsStaff]

    def get_queryset(self):
        return PlacetteSurvey.objects.active().select_related("organisation", "pole").order_by("id")


class PlacetteSurveyMobileListAPIView(ListAPIView):
    """Enquêtes placettes accessibles aux répondeurs. Retournés aux personnes ayant accès à
    au moins une placette à l'intérieur de l'enquête"""

    serializer_class = PlacetteSurveyMobileSerializer
    permission_classes: ClassVar[list] = [IsAuthenticated]

    def get_queryset(self):
        return (
            PlacetteSurvey.objects.active()
            .filter(is_published=True, placettes__accessors=self.request.user)
            .distinct()
            .select_related("organisation", "pole")
            .order_by("id")
        )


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
