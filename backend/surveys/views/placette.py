from __future__ import annotations

from typing import ClassVar

from django.shortcuts import get_object_or_404

from rest_framework import filters
from rest_framework.generics import ListCreateAPIView
from rest_framework.pagination import LimitOffsetPagination

from surveys.models import Placette, PlacetteSurvey
from surveys.permissions import IsStaff
from surveys.serializers import SimplePlacetteSerializer


class PlacettePagination(LimitOffsetPagination):
    default_limit = 20
    max_limit = 100


class PlacetteListCreateAPIView(ListCreateAPIView):
    """Liste et création des placettes d'une enquête. Réservé au staff."""

    serializer_class = SimplePlacetteSerializer
    permission_classes: ClassVar[list] = [IsStaff]
    pagination_class = PlacettePagination
    filter_backends: ClassVar[list] = [
        filters.UnaccentedSearchFilter,
    ]
    search_fields = (
        "code",
        "label",
    )

    def get_queryset(self):
        survey = get_object_or_404(PlacetteSurvey.objects.active(), pk=self.kwargs["pk"])
        return (
            Placette.objects.active()
            .filter(survey=survey)
            .select_related("created_by", "pole", "commune")
            .order_by("id")
        )
