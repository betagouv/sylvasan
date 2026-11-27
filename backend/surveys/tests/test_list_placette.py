from django.urls import reverse

from common.utils import authenticate
from rest_framework import status
from rest_framework.test import APITestCase

from surveys.factories import PlacetteFactory, PlacetteSurveyFactory


def _url(survey_pk):
    return reverse("placette_list_create", kwargs={"pk": survey_pk})


def _make_staff():
    authenticate.user.is_staff = True
    authenticate.user.save()


class TestListPlacettePermissions(APITestCase):
    def setUp(self):
        self.survey = PlacetteSurveyFactory()

    def test_non_authentifie_recoit_401(self):
        response = self.client.get(_url(self.survey.pk))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @authenticate
    def test_non_staff_recoit_403(self):
        response = self.client.get(_url(self.survey.pk))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @authenticate
    def test_staff_peut_lister(self):
        _make_staff()
        response = self.client.get(_url(self.survey.pk))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    @authenticate
    def test_enquete_inexistante_retourne_404(self):
        _make_staff()
        response = self.client.get(_url(99999))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    @authenticate
    def test_enquete_inactive_retourne_404(self):
        _make_staff()
        survey = PlacetteSurveyFactory(is_active=False)
        response = self.client.get(_url(survey.pk))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class TestListPlacetteContenu(APITestCase):
    @authenticate
    def test_retourne_les_placettes_de_lenquete(self):
        _make_staff()
        survey = PlacetteSurveyFactory()
        autre_survey = PlacetteSurveyFactory()
        PlacetteFactory(survey=survey)
        PlacetteFactory(survey=survey)
        PlacetteFactory(survey=autre_survey)

        response = self.client.get(_url(survey.pk))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

    @authenticate
    def test_exclut_les_placettes_inactives(self):
        _make_staff()
        survey = PlacetteSurveyFactory()
        PlacetteFactory(survey=survey, is_active=True)
        PlacetteFactory(survey=survey, is_active=False)

        response = self.client.get(_url(survey.pk))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    @authenticate
    def test_payload_contient_champs_attendus(self):
        _make_staff()
        survey = PlacetteSurveyFactory()
        placette = PlacetteFactory(survey=survey, label="P001", code="P001", lat=48.0, lon=2.0)

        response = self.client.get(_url(survey.pk))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        item = response.data["results"][0]
        self.assertEqual(item["id"], placette.pk)
        self.assertEqual(item["label"], "P001")
        self.assertEqual(item["code"], "P001")
        self.assertAlmostEqual(float(item["lat"]), 48.0)
        self.assertAlmostEqual(float(item["lon"]), 2.0)
        self.assertIn("created_by", item)
        self.assertIn("accessors", item)

    @authenticate
    def test_liste_vide_sans_placettes(self):
        _make_staff()
        survey = PlacetteSurveyFactory()
        response = self.client.get(_url(survey.pk))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)
        self.assertEqual(response.data["results"], [])


class TestListPlacettePagination(APITestCase):
    @authenticate
    def test_pagination_par_defaut_est_20(self):
        _make_staff()
        survey = PlacetteSurveyFactory()
        PlacetteFactory.create_batch(25, survey=survey)

        response = self.client.get(_url(survey.pk))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 25)
        self.assertEqual(len(response.data["results"]), 20)

    @authenticate
    def test_limit_offset_fonctionne(self):
        _make_staff()
        survey = PlacetteSurveyFactory()
        PlacetteFactory.create_batch(5, survey=survey)

        response = self.client.get(_url(survey.pk), {"limit": 2, "offset": 0})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertIsNotNone(response.data["next"])

    @authenticate
    def test_limit_max_est_100(self):
        _make_staff()
        survey = PlacetteSurveyFactory()
        PlacetteFactory.create_batch(110, survey=survey)

        response = self.client.get(_url(survey.pk), {"limit": 200})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 100)
