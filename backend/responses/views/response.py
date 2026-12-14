import csv
import datetime
import json
from typing import ClassVar

from django.db import IntegrityError, transaction
from django.db.models import Prefetch, Q
from django.http import HttpResponse
from django.utils import timezone

from django_filters import rest_framework as django_filters
from organisations.authentication import ApiKeyAuthentication
from organisations.models import Membership, MembershipType
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.filters import OrderingFilter
from rest_framework.generics import GenericAPIView, ListAPIView, ListCreateAPIView, RetrieveDestroyAPIView
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response as DRFResponse
from rest_framework_simplejwt.authentication import JWTAuthentication
from surveys.models import PlacetteSurvey, Survey
from surveys.serializers import PlacetteSurveyDisplaySerializer, SurveyDisplaySerializer

from responses.models import Response, ResponseImage
from responses.permissions import (
    CanCreateFollowUpResponse,
    CanCreatePlacetteResponse,
    CanCreateResponse,
    CanDeleteResponse,
    IsOrganisationAdminOrHasApiKey,
)
from responses.serializers import (
    FollowUpResponseSerializer,
    FullResponseSerializer,
    FullResponseSerializerWithFollowUps,
    ResponseDisplaySerializer,
    ResponseExportSerializer,
    ResponseImageListSerializer,
    ResponseSerializer,
)


class ResponsePagination(LimitOffsetPagination):
    """
    On ajoute dans le payload les enquêtes afin de pouvoir filtrer par enquête.
    """

    default_limit = 20
    max_limit = 100

    surveys: ClassVar[list] = []
    placette_surveys: ClassVar[list] = []

    def paginate_queryset(self, queryset, request, view=None):
        survey_ids = queryset.values_list("survey_id", flat=True).distinct().order_by()
        self.surveys = Survey.objects.filter(id__in=survey_ids)
        placette_survey_ids = queryset.values_list("placette_survey_id", flat=True).distinct().order_by()
        self.placette_surveys = PlacetteSurvey.objects.filter(id__in=placette_survey_ids)
        return super().paginate_queryset(queryset, request, view)

    def get_paginated_response(self, data):
        return DRFResponse(
            {
                "count": self.count,
                "next": self.get_next_link(),
                "previous": self.get_previous_link(),
                "results": data,
                "surveys": SurveyDisplaySerializer(self.surveys, many=True).data,
                "placette_surveys": PlacetteSurveyDisplaySerializer(self.placette_surveys, many=True).data,
            }
        )


class ResponseFilterSet(django_filters.FilterSet):
    created_after = django_filters.DateTimeFilter(field_name="creation_date", lookup_expr="gte")
    created_before = django_filters.DateTimeFilter(field_name="creation_date", lookup_expr="lte")
    survey = django_filters.NumberFilter(field_name="survey_id")
    placette_survey = django_filters.NumberFilter(field_name="placette_survey_id")
    include_follow_ups = django_filters.BooleanFilter(method="filter_include_follow_ups")

    class Meta:
        model = Response
        fields: ClassVar[list] = []

    def filter_include_follow_ups(self, queryset, name, value):
        if not value:
            return queryset.filter(survey_follow_up__isnull=True)
        return queryset

    def filter_queryset(self, queryset):
        # Quand le paramètre est absent, on exclut les suivis par défaut
        if "include_follow_ups" not in self.data:
            queryset = queryset.filter(survey_follow_up__isnull=True)
        return super().filter_queryset(queryset)


class ResponseQuerySetMixin:
    def get_queryset(self):
        user = self.request.user
        memberships = list(Membership.objects.filter(user=user))

        if not memberships:
            return Response.objects.none()

        query = Q()
        for membership in memberships:
            if membership.membership_type == MembershipType.RESPONDER:
                query |= Q(respondant=user)
            elif membership.pole_id is not None:
                # Répondant·es appartenant au pôle de l'admin (pour les enquêtes/suivis org)
                respondant_in_pole = Q(
                    respondant__memberships__pole_id=membership.pole_id,
                    respondant__memberships__organisation_id=membership.organisation_id,
                    respondant__memberships__membership_type=MembershipType.RESPONDER,
                )
                query |= (
                    Q(survey__pole_id=membership.pole_id)
                    | Q(survey_follow_up__pole_id=membership.pole_id)
                    | Q(placette_survey__pole_id=membership.pole_id)
                    | (
                        Q(survey__organisation_id=membership.organisation_id, survey__pole__isnull=True)
                        & respondant_in_pole
                    )
                    | (
                        Q(
                            survey_follow_up__organisation_id=membership.organisation_id,
                            survey_follow_up__pole__isnull=True,
                        )
                        & respondant_in_pole
                    )
                    | (
                        Q(
                            placette_survey__organisation_id=membership.organisation_id,
                            placette_survey__pole__isnull=True,
                        )
                        & respondant_in_pole
                    )
                )
            else:
                query |= (
                    Q(survey__organisation_id=membership.organisation_id)
                    | Q(survey_follow_up__organisation_id=membership.organisation_id)
                    | Q(placette_survey__organisation_id=membership.organisation_id)
                )

        return (
            Response.objects.active()
            .filter(query)
            .distinct()
            .select_related("survey", "survey__organisation", "survey__pole", "survey_follow_up", "placette_survey")
        )


_CLIENT_ID_CONSTRAINT = "responses_response_client_id_key"


class ResponseListCreateAPIView(ResponseQuerySetMixin, ListCreateAPIView):
    pagination_class = ResponsePagination
    filter_backends: ClassVar[list] = [
        django_filters.DjangoFilterBackend,
        OrderingFilter,
    ]
    ordering_fields: ClassVar[list[str]] = ["creation_date", "id"]
    filterset_class = ResponseFilterSet

    def get_serializer_class(self):
        if self.request.method == "GET":
            return ResponseDisplaySerializer
        if self.request.data.get("survey_follow_up"):
            return FollowUpResponseSerializer
        return ResponseSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            if self.request.data.get("survey_follow_up"):
                return [IsAuthenticated(), CanCreateFollowUpResponse()]
            if self.request.data.get("placette_survey"):
                return [IsAuthenticated(), CanCreatePlacetteResponse()]
            return [IsAuthenticated(), CanCreateResponse()]
        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        # Traitement de la clé d'idempotence : si le client_id est déjà connu, on retourne
        # la réponse existante sans créer de doublon. La contrainte unique en base est la vraie
        # garantie. On attrape l'IntegrityError pour gérer les soumissions simultanées.
        try:
            with transaction.atomic():
                return super().create(request, *args, **kwargs)
        except IntegrityError as e:
            # On peut obtenir la contrainte qui a généré l'IntegrityError :
            # https://docs.djangoproject.com/en/6.1/ref/exceptions/#django.db.IntegrityError
            constraint_attribute = getattr(e.__cause__, "diag", None)
            constraint = getattr(constraint_attribute, "constraint_name", None)
            if constraint == _CLIENT_ID_CONSTRAINT and request.data.get("client_id"):
                try:
                    existing = Response.objects.get(
                        client_id=request.data.get("client_id"),
                        respondant=request.user,
                    )
                    serializer = self.get_serializer(existing)
                    return DRFResponse(serializer.data, status=status.HTTP_200_OK)
                except Response.DoesNotExist:
                    return DRFResponse(status=status.HTTP_409_CONFLICT)
            raise

    def perform_create(self, serializer):
        serializer.save(respondant=self.request.user)


class ResponseRetrieveDestroyAPIView(ResponseQuerySetMixin, RetrieveDestroyAPIView):
    serializer_class = FullResponseSerializerWithFollowUps

    def perform_destroy(self, response):
        response.deactivate()

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .select_related("placette", "placette__commune")
            .prefetch_related(
                "images",
                "follow_up_responses",
                "follow_up_responses__images",
                "follow_up_responses__survey_follow_up",
                "follow_up_responses__respondant",
            )
        )

    def get_permissions(self):
        if self.request.method == "DELETE":
            return [IsAuthenticated(), CanDeleteResponse()]
        return [IsAuthenticated()]


class ResponseFullListAPIView(ListAPIView):
    """
    Retourne la liste complète des réponses de l'utilisateur·ice connecté·e.
    Seuls les rôles RESPONDER sont pris en compte — les ADMIN obtiennent une liste vide.
    """

    serializer_class = FullResponseSerializer
    permission_classes: ClassVar[list] = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        has_responder_membership = Membership.objects.filter(
            user=user, membership_type=MembershipType.RESPONDER
        ).exists()
        if not has_responder_membership:
            return Response.objects.none()
        return (
            Response.objects.active()
            .filter(respondant=user)
            .select_related("survey", "survey__organisation", "survey__pole", "survey_follow_up", "placette_survey")
            .prefetch_related("images")
        )


class ResponseExportBaseView(ResponseQuerySetMixin, GenericAPIView):
    permission_classes: ClassVar[list] = [IsAuthenticated]
    filter_backends: ClassVar[list] = [
        django_filters.DjangoFilterBackend,
        OrderingFilter,
    ]
    filterset_class = ResponseFilterSet
    serializer_class = ResponseExportSerializer
    pagination_class = None

    ordering_fields: ClassVar[list[str]] = ["creation_date", "id"]

    def get_queryset(self):
        follow_up_qs = (
            Response.objects.active()
            .select_related("survey_follow_up", "respondant")
            .prefetch_related("images")
            .order_by("creation_date")
        )
        return (
            super()
            .get_queryset()
            .select_related("respondant", "survey")
            .prefetch_related(
                "images",
                Prefetch("follow_up_responses", queryset=follow_up_qs),
            )
        )

    def get_filtered_queryset(self):
        queryset = self.get_queryset()
        return self.filter_queryset(queryset)


class ResponseJsonExportView(ResponseExportBaseView):
    def get(self, request, *args, **kwargs):
        queryset = self.get_filtered_queryset()
        serializer = self.get_serializer(queryset, many=True)
        content = json.dumps(serializer.data, ensure_ascii=False, indent=2)
        response = HttpResponse(content, content_type="application/json")
        response["Content-Disposition"] = 'attachment; filename="reponses.json"'
        return response


class ResponseCsvExportView(ResponseExportBaseView):
    def get(self, request, *args, **kwargs):
        import io

        queryset = self.get_filtered_queryset()
        serializer = self.get_serializer(queryset, many=True)

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "ID",
                "Type",
                "ID enquête",
                "Titre de l'enquête",
                "ID externe répondant",
                "Email répondant",
                "Répondant",
                "Statut",
                "Date de création",
                "Données",
            ]
        )
        for item in serializer.data:
            writer.writerow(_csv_row(item, "Principale"))
            for follow_up in item.get("follow_ups", []):
                writer.writerow(_csv_row(follow_up, "↳ Suivi"))

        response = HttpResponse(
            output.getvalue().encode("utf-8-sig"),
            content_type="text/csv; charset=utf-8-sig",
        )
        response["Content-Disposition"] = 'attachment; filename="reponses.csv"'
        return response


def _csv_row(item, type_label):
    survey = item.get("survey") or {}
    respondant = item.get("respondant") or {}
    first = respondant.get("first_name", "")
    last = respondant.get("last_name", "")
    return [
        item["id"],
        type_label,
        survey.get("id", ""),
        survey.get("title", ""),
        respondant.get("external_id") or "",
        respondant.get("email", ""),
        f"{first} {last}".strip(),
        item["status"],
        item["creation_date"],
        json.dumps(item["data"], ensure_ascii=False),
    ]


class ResponseImagesPagination(LimitOffsetPagination):
    default_limit = 100
    max_limit = 1000


class ResponseImagesListView(ListAPIView):
    """
    Retourne la liste paginée des images des réponses d'une organisation,
    filtrées par plage de dates (date de création de la réponse).

    Paramètres obligatoires :
    - start : date de début inclusive, format YYYY-MM-DD
    - end : date de fin exclusive, format YYYY-MM-DD

    Accessible uniquement aux utilisateurs ayant le rôle ADMIN
    dans l'organisation demandée.
    """

    authentication_classes: ClassVar[list] = [
        JWTAuthentication,
        SessionAuthentication,
        ApiKeyAuthentication,
    ]
    serializer_class = ResponseImageListSerializer
    permission_classes: ClassVar[list] = [IsOrganisationAdminOrHasApiKey]
    pagination_class = ResponseImagesPagination

    def get_queryset(self):
        org_id = self.kwargs["org_id"]
        start_str = self.request.query_params.get("start")
        end_str = self.request.query_params.get("end")

        if not start_str or not end_str:
            raise DRFValidationError({"detail": "Les paramètres 'start' et 'end' sont obligatoires."})

        try:
            start_date = datetime.date.fromisoformat(start_str)
            end_date = datetime.date.fromisoformat(end_str)
        except ValueError:
            raise DRFValidationError({"detail": "Les dates doivent être au format YYYY-MM-DD."})

        if start_date >= end_date:
            raise DRFValidationError({"detail": "La date 'start' doit être antérieure à la date 'end'."})

        start_dt = timezone.make_aware(datetime.datetime.combine(start_date, datetime.time.min))
        end_dt = timezone.make_aware(datetime.datetime.combine(end_date, datetime.time.min))

        return (
            ResponseImage.objects.filter(
                Q(response__survey__organisation_id=org_id) | Q(response__survey_follow_up__organisation_id=org_id),
                response__is_active=True,
                response__creation_date__gte=start_dt,
                response__creation_date__lt=end_dt,
            )
            .select_related("response")
            .order_by("response__creation_date", "id")
        )
