<route lang="json">
{
  "path": "/enquete-a-placettes/:id",
  "meta": {
    "authenticationRequired": true,
    "title": "Enquête",
    "defaultQueryParams": {
      "page": 1,
      "limit": 10,
      "recherche": ""
    }
  }
}
</route>

<script setup lang="ts">
import ProgressSpinner from "../components/ProgressSpinner.vue"
import { useApiFetch } from "../utils/data-fetching"
import { useRoute, useRouter } from "vue-router"
import { ref, computed, watch } from "vue"
import { useToastStore } from "../stores/toast"
import ConfirmDeleteModal from "../components/SurveyBuilder/ConfirmDeleteModal.vue"
import type { Placette, SurveySchema } from "../../../shared/types/survey"
import LatLonDisplay from "../components/LatLonDisplay.vue"
import { usePagination } from "../composables/usePagination"
import { DsfrButton } from "@gouvminint/vue-dsfr"
import PlacetteModal from "../components/PlacetteModal.vue"
import { useRootStore } from "../stores/root"

const route = useRoute()
const router = useRouter()
const store = useRootStore()
const activeAccordion = ref<number>()
const confirmDeleteOpened = ref(false)
const toast = useToastStore()
const selectedPlacette = ref<Placette | null>(null)
const placetteModalOpened = ref(false)

const {
  execute: deleteSurvey,
  isFetching: isDeleting,
  statusCode,
} = useApiFetch(`/placette-surveys/${route.params.id}`, {
  immediate: false,
}).delete()

const onConfirmDelete = async () => {
  await deleteSurvey()
  confirmDeleteOpened.value = false
  if (statusCode.value === 204) {
    toast.show("L'enquête a été supprimée.", "success")
    router.push({ name: "/PlacetteSurveyListPage" })
  } else {
    toast.show("Une erreur s'est produite.", "error")
  }
}

const { data: survey, isFetching } = useApiFetch(
  `/placette-surveys/${route.params.id}`,
).json()

// Fetch Placettes
const page = computed(() => parseInt(route.query.page as string))
const limit = computed(() => parseInt(route.query.limit as string))
const offset = computed(() => (page.value - 1) * limit.value)
const searchTerm = ref(route.query.recherche || "")

const placettesUrl = computed(() => {
  const params = new URLSearchParams()
  params.set("limit", String(limit.value))
  params.set("offset", String(offset.value))
  params.set("search", String(searchTerm.value))
  return `placette-surveys/${route.params.id}/placettes/?${params.toString()}`
})

const {
  data: placetteResponse,
  isFetching: isFetchingPlacettes,
  execute,
} = useApiFetch(placettesUrl).json()

const placettes = computed(() => placetteResponse.value?.results)
const placettesCount = computed(() => placetteResponse.value?.count)

const { totalPages, pages } = usePagination(placettesCount, limit)

// Placettes table

const rows = computed(() =>
  (placettes.value ?? []).map((placette: Placette) => ({
    rowData: [
      placette.code,
      placette.label,
      placette.dsfCoCode,
      {
        component: LatLonDisplay,
        lat: placette.lat,
        lon: placette.lon,
      },
      placette.commune
        ? `${placette.commune.codeInsee} - ${placette.commune.nom}`
        : "",
      {
        component: DsfrButton,
        label: "Ouvrir",
        tertiary: true,
        size: "sm",
        onClick: () => {
          selectedPlacette.value = placette
          placetteModalOpened.value = true
        },
      },
    ],
  })),
)

const headers = [
  { text: "Code" },
  { text: "Label" },
  { text: "Code CO" },
  { text: "Emplacement" },
  { text: "Commune" },
  "",
]

// Mise à jour de l'URL
const updateQuery = (newQuery: Record<string, string | number>) =>
  router.push({ query: { ...route.query, ...newQuery } })
const updatePage = (newPage: number) => updateQuery({ page: newPage + 1 })
const updateSearch = () =>
  updateQuery({ recherche: String(searchTerm.value), page: 1 })
const clearSearchIfEmpty = () => {
  if (!searchTerm.value) updateSearch()
}

watch(
  () => route.query,
  (query) => {
    searchTerm.value = query.recherche || ""
    execute()
  },
)

// Charge les entrées des vocabulaires du placette_schema une seule fois, dès que le survey est disponible.
watch(
  () => survey.value?.placetteSchema as SurveySchema | null | undefined,
  (schema) => store.fetchVocabulariesForSchema(schema),
  { immediate: true },
)
</script>

<template>
  <div class="fr-container">
    <DsfrBreadcrumb
      :links="[
        { to: '/dashboard', text: 'Dashboard' },
        { to: '/enquetes-a-placettes', text: 'Enquêtes à placettes' },
        { text: `Enquête « ${survey?.title || ''} »` },
      ]"
    />
    <div v-if="isFetching" class="flex justify-center my-20">
      <ProgressSpinner />
    </div>
    <div v-else-if="survey" class="mb-4">
      <h1 class="fr-h4">Enquête à placettes « {{ survey.title }} »</h1>
      <div class="mb-4 flex gap-2">
        <DsfrBadge type="none" :label="survey.organisation.name" />
        <DsfrBadge type="none" :label="survey.pole?.name || 'Tous les pôles'" />
        <div class="grow"></div>
        <DsfrButton
          label="Modifier"
          icon="ri-pencil-line"
          :disabled="isDeleting"
          @click="
            router.push({
              name: '/PlacetteSurveyModificationPage',
              params: { surveyId: survey.id },
            })
          "
        />
      </div>

      <div class="rounded bg-slate-100 border p-2 mb-4 border-slate-300">
        <div v-if="survey.isPublished" class="flex gap-2 items-center">
          <v-icon icon="ri-check-line" />
          <p class="mb-0! grow">
            L'enquête est visible et peut recevoir des réponses
          </p>
          <!-- <DsfrButton
            label="Désactiver l'enquête"
            size="sm"
            tertiary
            icon="ri-eye-off-line"
            @click="togglePublished(false)"
          /> -->
        </div>
        <div v-else class="flex gap-2 items-center">
          <v-icon icon="ri-eye-off-line" />
          <p class="mb-0! grow">
            L'enquête n'est pas visible et ne peut pas recevoir des réponses
          </p>
          <!-- <DsfrButton
            label="Activer l'enquête"
            size="sm"
            tertiary
            icon="ri-check-line"
            @click="togglePublished(true)"
          /> -->
        </div>
      </div>
      <!-- <div>
        <router-link
          :to="{
            name: '/ResponseListPage',
            query: { survey: route.params.id },
          }"
        >
          <v-icon icon="ri-file-list-line"></v-icon> Voir les réponses
        </router-link>
      </div> -->
      <div class="mt-8">
        <h2 class="fr-h5">
          <v-icon name="ri-road-map-line" scale="1.2" />
          Placettes
        </h2>

        <div class="mb-6 max-w-lg">
          <DsfrSearchBar
            @search="updateSearch"
            v-model="searchTerm"
            @update:modelValue="clearSearchIfEmpty"
          />
        </div>
        <div v-if="isFetchingPlacettes" class="flex justify-center my-20">
          <ProgressSpinner />
        </div>
        <p v-else-if="!placettesCount">
          <v-icon name="ri-information-line" scale="1.2" />
          {{
            searchTerm
              ? "Aucune placette trouvée"
              : "Aucune placette n'est assignée à cette enquête"
          }}
        </p>
        <template v-else>
          <DsfrTable :rows="rows" :headers="headers" />
          <div class="flex" v-if="totalPages > 1">
            <DsfrPagination
              :pages="pages"
              :current-page="page - 1"
              @update:currentPage="updatePage"
            />
            <div class="grow"></div>
            <div>
              <p v-if="placettesCount" class="fr-text--sm text-stone-500">
                {{ placettesCount }} placettes liées à cette enquête
              </p>
            </div>
          </div>
        </template>
      </div>

      <DsfrAccordionsGroup v-model="activeAccordion" class="mt-10">
        <DsfrAccordion id="accordion-1" title="Schema des champs persistents">
          <div>
            <pre>
<code>
  {{ survey.placetteSchema }}
</code>
            </pre>
          </div>
        </DsfrAccordion>
        <DsfrAccordion id="accordion-2" title="Schema des champs recurrents">
          <div>
            <pre>
<code>
  {{ survey.jsonSchema }}
</code>
            </pre>
          </div>
        </DsfrAccordion>
      </DsfrAccordionsGroup>

      <div class="mb-4 flex gap-2 border border-gray-200 p-4">
        <div class="grow"></div>

        <DsfrButton
          label="Supprimer l'enquête"
          secondary
          :icon="{
            name: 'ri-delete-bin-line',
            fill: '#c9191e',
          }"
          :disabled="isDeleting"
          @click="confirmDeleteOpened = true"
        />
      </div>
    </div>
    <ConfirmDeleteModal
      :opened="confirmDeleteOpened"
      title="Supprimer l'enquête ?"
      @confirm="onConfirmDelete"
      @close="confirmDeleteOpened = false"
    >
      <p>
        Êtes-vous sûr de vouloir supprimer l'enquête
        <strong>« {{ survey?.title }} »</strong> ?
      </p>
      <p class="fr-text--sm text-red-600">
        <v-icon name="ri-alert-line" class="mr-1" />
        Cette action supprimera également toutes les réponses associées à cette
        enquête.
      </p>
    </ConfirmDeleteModal>
    <PlacetteModal
      v-if="selectedPlacette"
      v-model="placetteModalOpened"
      :placette="selectedPlacette"
      :placetteSchema="survey.placetteSchema"
    />
  </div>
</template>

<style scoped>
.fr-table :deep(table) {
  @apply table!;
}
</style>
