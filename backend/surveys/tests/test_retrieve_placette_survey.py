from django.urls import reverse

from common.utils import authenticate
from organisations.factories import OrganisationFactory, PoleFactory
from rest_framework import status
from rest_framework.test import APITestCase

from surveys.factories import PlacetteFactory, PlacetteSurveyFactory

MOBILE_URL = reverse("mobile_placette_survey_list")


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
        self.assertEqual(data["organisation"]["id"], org.pk)
        self.assertEqual(data["pole"]["id"], pole.pk)
        self.assertTrue(data["is_published"])

    @authenticate
    def test_enquete_inactive_retourne_404(self):
        _make_staff()
        survey = PlacetteSurveyFactory(is_active=False)
        response = self.client.get(_url(survey.pk))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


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


class TestMobilePlacetteSurveyListPermissions(APITestCase):
    def test_non_authentifie_recoit_401(self):
        response = self.client.get(MOBILE_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @authenticate
    def test_utilisateur_authentifie_peut_acceder(self):
        response = self.client.get(MOBILE_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class TestMobilePlacetteSurveyListFiltrage(APITestCase):
    @authenticate
    def test_retourne_uniquement_les_enquetes_avec_placette_accessible(self):
        survey_accessible = PlacetteSurveyFactory(is_published=True)
        survey_non_accessible = PlacetteSurveyFactory(is_published=True)
        placette = PlacetteFactory(survey=survey_accessible)
        placette.accessors.add(authenticate.user)

        response = self.client.get(MOBILE_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [item["id"] for item in response.data]
        self.assertIn(survey_accessible.id, ids)
        self.assertNotIn(survey_non_accessible.id, ids)

    @authenticate
    def test_exclut_les_enquetes_non_publiees(self):
        survey = PlacetteSurveyFactory(is_published=False)
        placette = PlacetteFactory(survey=survey)
        placette.accessors.add(authenticate.user)

        response = self.client.get(MOBILE_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    @authenticate
    def test_exclut_les_enquetes_inactives(self):
        survey = PlacetteSurveyFactory(is_published=True, is_active=False)
        placette = PlacetteFactory(survey=survey)
        placette.accessors.add(authenticate.user)

        response = self.client.get(MOBILE_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    @authenticate
    def test_pas_de_doublons_si_plusieurs_placettes_accessibles(self):
        survey = PlacetteSurveyFactory(is_published=True)
        for _ in range(3):
            p = PlacetteFactory(survey=survey)
            p.accessors.add(authenticate.user)

        response = self.client.get(MOBILE_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    @authenticate
    def test_liste_vide_sans_placettes_accessibles(self):
        PlacetteSurveyFactory(is_published=True)

        response = self.client.get(MOBILE_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])


class TestMobilePlacetteSurveyListContenu(APITestCase):
    @authenticate
    def test_payload_contient_champs_attendus(self):
        org = OrganisationFactory()
        pole = PoleFactory(organisation=org)
        survey = PlacetteSurveyFactory(organisation=org, pole=pole, title="RPP mobile", is_published=True)
        placette = PlacetteFactory(survey=survey)
        placette.accessors.add(authenticate.user)

        response = self.client.get(MOBILE_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        item = response.data[0]
        self.assertEqual(item["id"], survey.id)
        self.assertEqual(item["title"], "RPP mobile")
        self.assertEqual(item["organisation"]["id"], org.id)
        self.assertEqual(item["pole"]["id"], pole.id)
        self.assertNotIn("is_published", item)
        self.assertIn("json_schema", item)
        self.assertIn("placette_schema", item)
        self.assertIn("placettes", item)

    @authenticate
    def test_placettes_contient_uniquement_les_placettes_accessibles(self):
        survey = PlacetteSurveyFactory(is_published=True)
        placette_accessible = PlacetteFactory(survey=survey, label="P-accessible")
        autre_placette = PlacetteFactory(survey=survey, label="P-inaccessible")
        placette_accessible.accessors.add(authenticate.user)
        # autre_placette n'est pas ajoutée aux accessors de l'utilisateur

        response = self.client.get(MOBILE_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        placettes = response.data[0]["placettes"]
        ids = [p["id"] for p in placettes]
        self.assertIn(placette_accessible.id, ids)
        self.assertNotIn(autre_placette.id, ids)

    @authenticate
    def test_placettes_contient_champs_attendus(self):
        survey = PlacetteSurveyFactory(is_published=True)
        placette = PlacetteFactory(survey=survey, label="P001", code="P001", lat=48.0, lon=2.0)
        placette.accessors.add(authenticate.user)

        response = self.client.get(MOBILE_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        p = response.data[0]["placettes"][0]
        self.assertEqual(p["id"], placette.id)
        self.assertEqual(p["label"], "P001")
        self.assertEqual(p["code"], "P001")
        self.assertAlmostEqual(float(p["lat"]), 48.0)
        self.assertAlmostEqual(float(p["lon"]), 2.0)
        self.assertIn("characteristics", p)
        self.assertIn("commune", p)
        self.assertNotIn("created_by", p)
        self.assertNotIn("accessors", p)
