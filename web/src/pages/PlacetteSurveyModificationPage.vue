<route lang="json">
{
  "path": "/modification-enquete-a-placettes/:surveyId",
  "meta": {
    "authenticationRequired": true,
    "title": "Modification d'enquête à placettes"
  }
}
</route>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue"
import SurveyBuilder from "../components/SurveyBuilder/index.vue"
import type { SurveySchema } from "@shared-types/survey"
import type { Placette } from "../../../shared/types/survey"
import { useApiFetch } from "../utils/data-fetching.ts"
import { useToastStore } from "../stores/toast.ts"
import { useRouter, useRoute } from "vue-router"
import { useRootStore } from "../stores/root.ts"
import * as z from "zod"
import ProgressSpinner from "../components/ProgressSpinner.vue"
import EmptyPageTitleModal from "../components/SurveyBuilder/EmptyPageTitleModal.vue"
import { useAdminScopeSelection } from "../composables/useAdminScopeSelection.ts"
import { usePagination } from "../composables/usePagination.ts"
import LatLonDisplay from "../components/LatLonDisplay.vue"
import PlacetteSurveySidebar from "../components/PlacetteSurveySidebar.vue"
import PlacetteModal from "../components/PlacetteModal.vue"
import { DsfrButton } from "@gouvminint/vue-dsfr"

type Section = "json_schema" | "placette_schema" | "placettes"
const VALID_SECTIONS: Section[] = [
  "json_schema",
  "placette_schema",
  "placettes",
]

const route = useRoute()
const router = useRouter()
const store = useRootStore()
const toast = useToastStore()

const isFetching = ref(true)
const existingSurveyId = computed(() => route.params.surveyId)

// Section active dérivée du hash de l'URL
const activeSection = computed<Section>(() => {
  const hash = route.hash.slice(1) as Section
  return VALID_SECTIONS.includes(hash) ? hash : "json_schema"
})

// Récupération de l'enquête existante
const {
  execute,
  data: existingSurvey,
  onFetchError,
  onFetchResponse,
} = useApiFetch(`/placette-surveys/${existingSurveyId.value}`, {
  immediate: false,
}).json()

onFetchError(() => {
  toast.show("Enquête introuvable", "error")
  router.push({ name: "/PlacetteSurveyListPage" })
})

onFetchResponse(async () => {
  schema.value = existingSurvey.value.jsonSchema ?? emptySchema()
  placetteSchema.value = existingSurvey.value.placetteSchema ?? emptySchema()
  title.value = existingSurvey.value.title
  selectedOrganisationId.value = existingSurvey.value.organisation?.id
    ? String(existingSurvey.value.organisation.id)
    : ""
  await nextTick()
  selectedPoleOption.value = existingSurvey.value.pole?.id
    ? String(existingSurvey.value.pole?.id)
    : ""
  isFetching.value = false
})

if (existingSurveyId.value) {
  execute()
} else {
  isFetching.value = false
}

// Formulaire
const {
  selectedOrganisationId,
  selectedPoleOption,
  organisation,
  pole,
  orgOptions,
  poleOptions,
  showPoleSelect,
  hasOrgLevelAdmin,
  uniqueAdminOrgs,
  scopeValidator,
} = useAdminScopeSelection()

const title = ref("")

type FormErrors = {
  formErrors: string[]
  fieldErrors: Record<string, string[]>
}
const emptyErrors = (): FormErrors => ({ formErrors: [], fieldErrors: {} })

// Erreurs séparées par schéma pour que les erreurs d'un onglet restent visibles
// même quand l'utilisateur navigue vers un autre onglet.
const schemaErrors = ref<FormErrors>(emptyErrors())
const placetteSchemaErrors = ref<FormErrors>(emptyErrors())

// Les champs partagés (titre, organisation, pôle) sont portés par schemaErrors.
function clearSchemaFieldError(field: string) {
  if (schemaErrors.value.fieldErrors[field])
    delete schemaErrors.value.fieldErrors[field]
}
function clearPlacetteSchemaFieldError(field: string) {
  if (placetteSchemaErrors.value.fieldErrors[field])
    delete placetteSchemaErrors.value.fieldErrors[field]
}

function emptySchema(): SurveySchema {
  return {
    version: "1.0",
    fields: [],
    pages: [{ id: "page_1", title: "Page 1", fields: [] }],
  }
}

const schema = ref<SurveySchema>(emptySchema())
const placetteSchema = ref<SurveySchema>(emptySchema())

// Charge les entrées des vocabulaires du placette_schema une seule fois, dès que le schéma est disponible.
watch(
  () => placetteSchema.value,
  (schema) => store.fetchVocabulariesForSchema(schema),
  { immediate: true },
)

const pageTitleModalOpened = ref(false)

const payload = computed(() => ({
  organisation: organisation.value,
  pole: pole.value,
  title: title.value,
  jsonSchema: schema.value,
  placetteSchema: placetteSchema.value,
  campaign: null,
  createdBy: store.loggedUser?.id,
}))

const createOrUpdateSurvey = async () => {
  // Vérification des titres de page manquants dans les deux schémas
  const eitherSchemaHasUntitledPage =
    schema.value.pages?.some((p) => !p.title || p.title.trim() === "") ||
    placetteSchema.value.pages?.some((p) => !p.title || p.title.trim() === "")
  if (eitherSchemaHasUntitledPage) {
    pageTitleModalOpened.value = true
    return
  }

  let hasErrors = false

  try {
    scopeValidator.parse({
      title: title.value,
      fields: schema.value.fields,
      organisation: organisation.value,
      pole: pole.value,
    })
    schemaErrors.value = emptyErrors()
  } catch (error) {
    if (error instanceof z.ZodError) schemaErrors.value = z.flattenError(error)
    hasErrors = true
  }

  try {
    scopeValidator.parse({
      title: title.value,
      fields: placetteSchema.value.fields,
      organisation: organisation.value,
      pole: pole.value,
    })
    placetteSchemaErrors.value = emptyErrors()
  } catch (error) {
    if (error instanceof z.ZodError)
      placetteSchemaErrors.value = z.flattenError(error)
    hasErrors = true
  }

  if (hasErrors) return

  const saveFunction = existingSurveyId.value
    ? useApiFetch(`/placette-surveys/${existingSurveyId.value}`).put
    : useApiFetch("/placette-surveys/").post

  const { response } = await saveFunction(payload).json()
  if (response.value?.ok) {
    const message = existingSurveyId.value
      ? "Enquête modifiée"
      : "Enquête créée"
    toast.show(message, "success")
    router.push({ name: "/PlacetteSurveyListPage" })
  } else {
    toast.show("Une erreur s'est produite", "error")
  }
}

// Placettes
const placettePage = ref(1)
const placetteLimit = ref(10)
const placetteSearchTerm = ref("")
const placetteOffset = computed(
  () => (placettePage.value - 1) * placetteLimit.value,
)

const placettesUrl = computed(() => {
  if (!existingSurveyId.value) return null
  const params = new URLSearchParams()
  params.set("limit", String(placetteLimit.value))
  params.set("offset", String(placetteOffset.value))
  params.set("search", String(placetteSearchTerm.value))
  return `placette-surveys/${existingSurveyId.value}/placettes/?${params.toString()}`
})

const {
  data: placetteResponse,
  isFetching: isFetchingPlacettes,
  execute: executePlacettes,
} = useApiFetch(() => placettesUrl.value ?? "").json()

const placettes = computed(() => placetteResponse.value?.results)
const placettesCount = computed(() => placetteResponse.value?.count)

const selectedPlacette = ref<Placette | null>(null)
const placetteModalOpened = ref(false)
const { totalPages: placetteTotalPages, pages: placettePages } = usePagination(
  placettesCount,
  placetteLimit,
)

const placetteRows = computed(() =>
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

const placetteHeaders = [
  { text: "Code" },
  { text: "Label" },
  { text: "Code CO" },
  { text: "Emplacement" },
  { text: "Commune" },
  "",
]

const search = () => {
  placettePage.value = 1
  executePlacettes()
}
const clearSearchIfEmpty = () => {
  if (!placetteSearchTerm.value) search()
}

const updatePlacettePage = (newPage: number) => {
  placettePage.value = newPage + 1
}

watch(placettePage, () => executePlacettes())
</script>

<template>
  <div class="fr-container">
    <DsfrBreadcrumb
      :links="[
        { to: '/dashboard', text: 'Dashboard' },
        { text: 'Mon enquête à placettes' },
      ]"
    />
    <div
      v-if="existingSurveyId && isFetching"
      class="flex justify-center my-20"
    >
      <ProgressSpinner />
    </div>
    <div v-else>
      <h1 class="fr-h4">
        <span v-if="existingSurveyId"
          >Enquête à placettes « {{ existingSurvey?.title }} »</span
        >
        <span v-else>Créer une nouvelle enquête </span>
        <span v-if="uniqueAdminOrgs.length === 1"
          >pour {{ uniqueAdminOrgs[0].name }}</span
        >
      </h1>
      <div v-if="existingSurveyId" class="flex mb-6">
        <DsfrAlert
          type="warning"
          description="La modification d'une enquête existante peut entraîner des jeux de
        données incompatibles"
          :small="true"
        />
      </div>
      <div class="flex gap-8">
        <DsfrInputGroup :error-message="schemaErrors?.fieldErrors?.title?.[0]">
          <DsfrInput
            class="max-w-sm"
            label="Titre de l'enquête"
            :required="true"
            label-visible
            v-model="title"
            @update:modelValue="clearSchemaFieldError('title')"
          />
        </DsfrInputGroup>
        <DsfrSelect
          v-if="uniqueAdminOrgs.length > 1"
          v-model="selectedOrganisationId"
          class="max-w-sm"
          label="Organisation"
          :options="orgOptions"
          :required="true"
          :error-message="schemaErrors?.fieldErrors?.organisation?.[0]"
          @update:modelValue="clearSchemaFieldError('organisation')"
        />
        <DsfrSelect
          v-if="showPoleSelect"
          v-model="selectedPoleOption"
          class="max-w-sm"
          label="Pôle"
          :options="poleOptions"
          :required="!hasOrgLevelAdmin"
          :error-message="schemaErrors?.fieldErrors?.pole?.[0]"
          @update:modelValue="clearSchemaFieldError('pole')"
        />
      </div>

      <div class="sm:grid sm:grid-cols-12">
        <div class="hidden sm:block col-span-2">
          <div class="sticky top-2">
            <PlacetteSurveySidebar :activeSection="activeSection" />
          </div>
        </div>
        <div class="col-span-12 sm:col-span-10 bg-grey-975!">
          <!-- Champs à remplir (json_schema) -->
          <div v-if="activeSection === 'json_schema'" class="my-2 px-2">
            <DsfrAlert
              v-if="placetteSchemaErrors.fieldErrors.fields?.length"
              type="error"
              :small="true"
              description="Des erreurs existent dans l'onglet « Champs persistents »."
              class="mb-4"
            />
            <p>
              <v-icon name="ri-survey-line" scale="1.2" /> Ces champs seront
              remplis par les CO à chaque observation.
            </p>
            <SurveyBuilder
              v-model="schema"
              @update:modelValue="clearSchemaFieldError('fields')"
            />
            <p
              v-if="schemaErrors?.fieldErrors?.fields?.[0]"
              class="fr-error-text"
            >
              {{ schemaErrors.fieldErrors.fields[0] }}
            </p>
          </div>

          <!-- Champs persistents (placette_schema) -->
          <div
            v-else-if="activeSection === 'placette_schema'"
            class="my-2 px-2"
          >
            <DsfrAlert
              v-if="schemaErrors.fieldErrors.fields?.length"
              type="error"
              :small="true"
              description="Des erreurs existent dans l'onglet « Champs à remplir »."
              class="mb-4"
            />
            <p>
              <v-icon name="ri-book-marked-line" scale="1.2" /> Ces champs sont
              demandés à la création d'une placette et persistés par la suite.
            </p>
            <SurveyBuilder
              v-model="placetteSchema"
              @update:modelValue="clearPlacetteSchemaFieldError('fields')"
            />
            <p
              v-if="placetteSchemaErrors?.fieldErrors?.fields?.[0]"
              class="fr-error-text"
            >
              {{ placetteSchemaErrors.fieldErrors.fields[0] }}
            </p>
          </div>

          <!-- Placettes -->
          <div v-else-if="activeSection === 'placettes'" class="my-2 px-2">
            <div v-if="!existingSurveyId" class="fr-callout">
              <p class="fr-callout__text">
                Enregistrez d'abord l'enquête pour gérer les placettes.
              </p>
            </div>
            <template v-else>
              <div class="flex">
                <div class="mb-6 w-lg">
                  <DsfrSearchBar
                    @search="search"
                    v-model="placetteSearchTerm"
                    @update:modelValue="clearSearchIfEmpty"
                  />
                </div>
                <div class="grow"></div>
                <p
                  class="fr-text--sm text-stone-500"
                  v-if="!isFetchingPlacettes && placettesCount"
                >
                  {{ placettesCount }} placettes
                </p>
                <p
                  class="fr-text--sm text-stone-500"
                  v-if="!isFetchingPlacettes && !placettesCount"
                >
                  {{
                    placetteSearchTerm
                      ? "Aucune placette trouvée"
                      : "Aucune placette assignée à cette enquête"
                  }}
                </p>
              </div>
              <div v-if="isFetchingPlacettes" class="flex justify-center my-20">
                <ProgressSpinner />
              </div>
              <template v-else>
                <DsfrTable :rows="placetteRows" :headers="placetteHeaders" />
                <div class="flex" v-if="placetteTotalPages > 1">
                  <DsfrPagination
                    :pages="placettePages"
                    :current-page="placettePage - 1"
                    @update:currentPage="updatePlacettePage"
                  />
                </div>
              </template>
            </template>
          </div>
        </div>
      </div>

      <div class="flex justify-end my-6">
        <DsfrButton
          label="Sauvegarder"
          icon="ri-cloud-line"
          size="large"
          @click="createOrUpdateSurvey"
        />
      </div>
    </div>
  </div>

  <EmptyPageTitleModal v-model="pageTitleModalOpened" />
  <PlacetteModal
    v-if="selectedPlacette"
    v-model="placetteModalOpened"
    :placette="selectedPlacette"
    :placetteSchema="placetteSchema"
  />
</template>

<style scoped>
.fr-sidemenu {
  padding-right: 0;
}
.fr-table {
  margin-top: 0;
}
.fr-table :deep(table) {
  @apply table!;
}
</style>
