from django.urls import reverse

from common.utils import authenticate
from organisations.factories import OrganisationFactory
from rest_framework import status
from rest_framework.test import APITestCase

from surveys.factories import PlacetteSurveyFactory

URL = reverse("placette_survey_list_create")


def _make_staff():
    """Passe l'utilisateur authentifié en staff."""
    authenticate.user.is_staff = True
    authenticate.user.save()


class TestListPlacetteSurveyPermissions(APITestCase):
    def test_non_authentifie_recoit_401(self):
        response = self.client.get(URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @authenticate
    def test_utilisateur_non_staff_recoit_403(self):
        response = self.client.get(URL)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @authenticate
    def test_staff_peut_lister(self):
        _make_staff()
        response = self.client.get(URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class TestListPlacetteSurveyContenu(APITestCase):
    @authenticate
    def test_retourne_toutes_les_enquetes_placettes(self):
        _make_staff()
        PlacetteSurveyFactory()
        PlacetteSurveyFactory()
        response = self.client.get(URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    @authenticate
    def test_payload_contient_champs_attendus(self):
        _make_staff()
        org = OrganisationFactory()
        survey = PlacetteSurveyFactory(organisation=org, title="RPP test", is_published=True)
        response = self.client.get(URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        item = response.data[0]
        for field in ("id", "title", "organisation", "pole", "is_published", "is_active", "creation_date"):
            self.assertIn(field, item)
        self.assertEqual(item["id"], survey.id)
        self.assertEqual(item["title"], "RPP test")
        self.assertEqual(item["organisation"], org.id)
        self.assertTrue(item["is_published"])

    @authenticate
    def test_inclut_les_enquetes_inactives(self):
        """Le staff voit toutes les enquêtes, y compris celles soft-deletées."""
        _make_staff()
        PlacetteSurveyFactory(is_active=True)
        PlacetteSurveyFactory(is_active=False)
        response = self.client.get(URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    @authenticate
    def test_liste_vide_sans_enquetes(self):
        _make_staff()
        response = self.client.get(URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])
