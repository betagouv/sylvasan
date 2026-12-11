import { createRouter, createWebHistory } from "@ionic/vue-router"
import LoginPage from "../pages/LoginPage.vue"
import type { RouteRecordRaw } from "vue-router"
import { useAuthStore } from "../stores/auth"
import AppShell from "../pages/AppShell.vue"

import PositionPage from "../pages/PositionPage.vue"
import ResponseListPage from "../pages/ResponseListPage/index.vue"
import SurveyPage from "../pages/SurveyPage.vue"
import MapsPage from "../pages/MapsPage/index.vue"
import SettingsPage from "../pages/SettingsPage.vue"
import MapDownloadPage from "../pages/MapDownloadPage.vue"
import MapPreviewPage from "../pages/MapPreviewPage.vue"
import ResponseSummaryPage from "../pages/ResponseSummaryPage.vue"
import PlacetteListPage from "../pages/PlacetteListPage/index.vue"
import PlacetteSurveyPage from "../pages/PlacetteSurveyPage.vue"

const routes: Array<RouteRecordRaw> = [
  {
    path: "/",
    redirect: "/carte",
  },
  {
    path: "/",
    component: AppShell,
    children: [
      {
        path: "carte",
        name: "PositionPage",
        component: PositionPage,
      },
      {
        path: "observations",
        name: "ResponseListPage",
        component: ResponseListPage,
      },
      {
        path: "cartes",
        name: "MapsPage",
        component: MapsPage,
      },
      {
        path: "parametres",
        name: "SettingsPage",
        component: SettingsPage,
      },
    ],
  },
  {
    path: "/s-identifier",
    name: "LoginPage",
    component: LoginPage,
  },
  {
    path: "/telecharger-une-carte",
    name: "MapDownloadPage",
    component: MapDownloadPage,
  },
  {
    path: "/apercu-carte/:id",
    name: "MapPreviewPage",
    component: MapPreviewPage,
  },
  {
    path: "/enquete/:id",
    name: "SurveyPage",
    component: SurveyPage,
  },
  {
    path: "/enquete/:id/draft/:localId",
    name: "SurveyDraft",
    component: SurveyPage,
  },
  {
    path: "/observations/:responseId",
    name: "ResponseSummaryPage",
    component: ResponseSummaryPage,
  },
  {
    path: "/enquete-a-placettes/:id/placettes",
    name: "PlacetteListPage",
    component: PlacetteListPage,
  },
  {
    path: "/enquete-a-placettes/:id/placettes/:placetteId",
    name: "PlacetteSurveyPage",
    component: PlacetteSurveyPage,
  },
  {
    path: "/enquete-a-placettes/:id/placettes/:placetteId/draft/:localId",
    name: "PlacetteSurveyDraft",
    component: PlacetteSurveyPage,
  },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

router.beforeEach(async (to) => {
  const authStore = useAuthStore()
  if (!authStore.ready) await authStore.bootstrap()
  if (!authStore.isLoggedIn && to.name !== "LoginPage")
    return { name: "LoginPage" }
  if (authStore.isLoggedIn && to.name === "LoginPage")
    return { name: "PositionPage" }
})

export default router
