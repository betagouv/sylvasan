import { defineStore } from "pinia"
import { Preferences } from "@capacitor/preferences"
import { useApiFetch } from "../utils/data-fetching"
import type { PlacetteSurvey, Survey } from "@shared-types/survey"

const SURVEYS_KEY = "surveys_cache"
const SURVEYS_SYNCED_AT_KEY = "surveys_synced_at"
const PLACETTE_SURVEYS_KEY = "placette_surveys_cache"

export const useSurveysStore = defineStore("surveys", {
  state: () => ({
    surveys: [] as Survey[],
    placetteSurveys: [] as PlacetteSurvey[],
    syncedAt: null as string | null,
    syncing: false,
  }),

  getters: {
    getSurveyById: (s) => (id: number) =>
      s.surveys.find((survey) => survey.id === id),

    getFollowUpById: (s) => (id: number) =>
      s.surveys.flatMap((survey) => survey.followUps).find((fu) => fu.id === id),

    getPlacetteSurveyById: (s) => (id: number) =>
      s.placetteSurveys.find((survey) => survey.id === id),
  },

  actions: {
    async loadFromStorage() {
      const [surveysRaw, placetteSurveysRaw, syncedAt] = await Promise.all([
        Preferences.get({ key: SURVEYS_KEY }),
        Preferences.get({ key: PLACETTE_SURVEYS_KEY }),
        Preferences.get({ key: SURVEYS_SYNCED_AT_KEY }),
      ])
      if (surveysRaw.value) {
        this.surveys = JSON.parse(surveysRaw.value)
      }
      if (placetteSurveysRaw.value) {
        this.placetteSurveys = JSON.parse(placetteSurveysRaw.value)
      }
      this.syncedAt = syncedAt.value
    },

    async persist() {
      await Promise.all([
        Preferences.set({
          key: SURVEYS_KEY,
          value: JSON.stringify(this.surveys),
        }),
        Preferences.set({
          key: PLACETTE_SURVEYS_KEY,
          value: JSON.stringify(this.placetteSurveys),
        }),
        Preferences.set({
          key: SURVEYS_SYNCED_AT_KEY,
          value: new Date().toISOString(),
        }),
      ])
    },

    async sync() {
      // À utiliser lors d'un pull to refresh par exemple
      this.syncing = true
      try {
        const [{ data: surveysData, response: surveysResponse }, { data: placetteSurveysData, response: placetteSurveysResponse }] =
          await Promise.all([
            useApiFetch("/mobile/surveys/").get().json(),
            useApiFetch("/mobile/placette-surveys/").get().json(),
          ])
        if (!surveysResponse.value?.ok) throw new Error("Sync surveys failed")
        if (!placetteSurveysResponse.value?.ok) throw new Error("Sync placette-surveys failed")
        this.surveys = surveysData.value
        this.placetteSurveys = placetteSurveysData.value
        this.syncedAt = new Date().toISOString()
        await this.persist()
      } finally {
        this.syncing = false
      }
    },

    async bootstrap() {
      await this.loadFromStorage()
      try {
        await this.sync()
      } catch {
        // On échoue en silence : on est peut-être hors ligne
      }
    },
  },
})
