<route lang="json">
{
  "path": "/enquetes-a-placettes",
  "meta": {
    "authenticationRequired": true,
    "title": "Mes enquêtes à placettes",
    "defaultQueryParams": {
      "page": 1,
      "limit": 10,
      "created_after": "",
      "created_before": "",
      "triage": "-creation_date",
      "organisation": ""
    }
  }
}
</route>

<script setup lang="ts">
import { computed } from "vue"
import ProgressSpinner from "../components/ProgressSpinner.vue"
import { useApiFetch } from "../utils/data-fetching"
import { onMounted } from "vue"
import type { PlacetteSurvey } from "@shared-types/survey"

const url = "/placette-surveys/"

const { data, execute, isFetching } = useApiFetch(url).get().json()

onMounted(execute)

const headers = ["ID", "Titre", "Organisation", "Pole", "Date de création", ""]
const rows = computed(() =>
  (data.value ?? []).map((survey: PlacetteSurvey) => ({
    rowData: [
      survey.id,
      {
        component: "router-link",
        text: survey.title,
        class: "font-bold",
        to: { name: "/PlacetteSurveyPage", params: { id: survey.id } },
      },
      survey.organisation?.name ?? "—",
      survey.pole?.name ?? "—",
      new Date(survey.creationDate ?? "").toLocaleDateString("fr-FR", {
        day: "numeric",
        month: "long",
      }),
      survey.isPublished === false
        ? {
            component: "v-icon",
            icon: "ri-eye-off-line",
          }
        : "",
    ],
  })),
)
</script>

<template>
  <div class="fr-container">
    <DsfrBreadcrumb
      :links="[
        { to: '/dashboard', text: 'Dashboard' },
        { text: 'Mes enquêtes à placettes' },
      ]"
    />
    <div v-if="isFetching" class="flex justify-center my-20">
      <ProgressSpinner />
    </div>
    <div
      v-else-if="data && !data.length"
      class="border rounded border-slate-200 p-10 mb-10"
    >
      <p class="text-stone-500 italic mb-0!">
        Aucune enquête à placettes n'a été créée
      </p>
    </div>
    <template v-else-if="data?.length">
      <DsfrTable :rows="rows" :headers="headers" />
    </template>
  </div>
</template>

<style scoped>
.fr-table :deep(table) {
  @apply table!;
}
</style>
