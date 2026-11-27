from django.urls import reverse

from common.utils import authenticate
from organisations.factories import OrganisationFactory, PoleFactory
from rest_framework import status
from rest_framework.test import APITestCase

from surveys.factories import PlacetteSurveyFactory


def _url(pk):
    return reverse("placette_survey_retrieve_update_destroy", kwargs={"pk": pk})


def _make_staff():
    authenticate.user.is_staff = True
    authenticate.user.save()


class TestRetrievePlacetteSurveyPermissions(APITestCase):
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
    def test_staff_peut_recuperer(self):
        _make_staff()
        response = self.client.get(_url(self.survey.pk))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    @authenticate
    def test_inexistant_retourne_404(self):
        _make_staff()
        response = self.client.get(_url(99999))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class TestRetrievePlacetteSurveyContenu(APITestCase):
    @authenticate
    def test_payload_contient_champs_attendus(self):
        _make_staff()
        org = OrganisationFactory()
        pole = PoleFactory(organisation=org)
        survey = PlacetteSurveyFactory(organisation=org, pole=pole, title="Enquête RPP", is_published=True)

        response = self.client.get(_url(survey.pk))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data
        self.assertEqual(data["id"], survey.pk)
        self.assertEqual(data["title"], "Enquête RPP")
        self.assertEqual(data["organisation"], org.pk)
        self.assertEqual(data["pole"], pole.pk)
        self.assertTrue(data["is_published"])
        self.assertTrue(data["is_active"])

    @authenticate
    def test_enquete_inactive_accessible_au_staff(self):
        _make_staff()
        survey = PlacetteSurveyFactory(is_active=False)
        response = self.client.get(_url(survey.pk))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["is_active"])


class TestUpdatePlacetteSurvey(APITestCase):
    @authenticate
    def test_patch_met_a_jour_le_titre(self):
        _make_staff()
        survey = PlacetteSurveyFactory(title="Ancien titre")

        response = self.client.patch(_url(survey.pk), {"title": "Nouveau titre"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        survey.refresh_from_db()
        self.assertEqual(survey.title, "Nouveau titre")

    @authenticate
    def test_patch_publie_enquete(self):
        _make_staff()
        survey = PlacetteSurveyFactory(is_published=False)

        response = self.client.patch(_url(survey.pk), {"is_published": True}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        survey.refresh_from_db()
        self.assertTrue(survey.is_published)

    @authenticate
    def test_non_staff_ne_peut_pas_modifier(self):
        survey = PlacetteSurveyFactory(title="Original")
        response = self.client.patch(_url(survey.pk), {"title": "Modifié"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class TestDeletePlacetteSurvey(APITestCase):
    @authenticate
    def test_delete_desactive_enquete(self):
        _make_staff()
        survey = PlacetteSurveyFactory(is_active=True)

        response = self.client.delete(_url(survey.pk))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        survey.refresh_from_db()
        self.assertFalse(survey.is_active)

    @authenticate
    def test_non_staff_ne_peut_pas_supprimer(self):
        survey = PlacetteSurveyFactory()
        response = self.client.delete(_url(survey.pk))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
