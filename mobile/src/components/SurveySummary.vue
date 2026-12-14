<script setup lang="ts">
import { computed } from "vue"
import type { ResponseFull, LocalResponse } from "@shared-types/response"
import type {
  Survey,
  SurveyField,
  PlacetteSurvey,
  Placette,
} from "@shared-types/survey"
import ResponseBadge from "./ResponseBadge.vue"
import FieldSummary from "./FieldSummary.vue"
import PlacetteInfoAccordion from "./PlacetteInfoAccordion.vue"
import { formatDate } from "../composables/offlineMapMetadata"
import { evaluateCondition } from "@shared-utils/survey"
import { validateResponse } from "@shared-utils/validateField"
import { DsfrButton } from "@gouvminint/vue-dsfr"

const { response, data, survey, placette } = defineProps<{
  response?: ResponseFull | LocalResponse
  data?: Record<string, unknown>
  survey: Survey | PlacetteSurvey
  placette?: Placette
}>()

const emit = defineEmits<{ goToPage: [page: number] }>()

const isRemote = (res: LocalResponse | ResponseFull): res is ResponseFull =>
  (<ResponseFull>res).id !== undefined

// On montre la validation seulement quand la réponse n'est pas encore sauvegardée dans le backend
const showValidation = computed(() => !response)

const resolvedData = computed(() => response?.data ?? data ?? {})

const visibleFields = computed(() =>
  survey.jsonSchema.fields.filter(
    (f) => !f.condition || evaluateCondition(f.condition, resolvedData.value),
  ),
)

const visibleFieldIds = computed(
  () => new Set(visibleFields.value.map((f) => f.id)),
)

const validationErrors = computed(() =>
  showValidation.value
    ? validateResponse(
        survey.jsonSchema.fields,
        resolvedData.value,
        visibleFieldIds.value,
      )
    : {},
)

// Liste de sections — une par page si le schéma a des pages, sinon une seule section plate.
// Chaque section avec `pageNumber` est une vraie page (en-tête affiché).
const sections = computed(() => {
  const schema = survey.jsonSchema
  if (!schema.pages || schema.pages.length <= 1) {
    return [
      {
        pageNumber: null as number | null,
        title: null as string | null,
        fields: visibleFields.value,
        errorCount: 0,
      },
    ]
  }
  return schema.pages.map((page, index) => {
    const fields = page.fields
      .map((fid) => schema.fields.find((f) => f.id === fid))
      .filter((f): f is SurveyField => f !== undefined)
      .filter((f) => visibleFieldIds.value.has(f.id))
    const errorCount = fields.filter((f) => validationErrors.value[f.id]).length
    return {
      pageNumber: index + 1,
      title: page.title ?? `Page ${index + 1}`,
      fields,
      errorCount,
    }
  })
})
</script>

<template>
  <div>
    <div class="p-4 bg-blue-france-975">
      <ResponseBadge v-if="response" :response="response" />
      <h1 class="fr-h3 mb-3!">{{ survey.title }}</h1>
      <p
        v-if="response && isRemote(response) && response.creationDate"
        class="mb-0! fr-text--sm font-bold text-stone-600"
      >
        <v-icon scale="0.8" icon="ri-calendar-line" class="mr-1"></v-icon
        >Envoyée le
        {{ formatDate(response.creationDate) }}
      </p>
      <div class="flex" v-if="placette?.label">
        <p class="mb-0! fr-text--sm font-bold text-stone-600">
          <v-icon icon="ri-road-map-line" scale="0.8" />
          Placette {{ placette?.label }}
        </p>
      </div>
      <PlacetteInfoAccordion
        id="placette-info-accordion"
        class="mt-4"
        v-if="placette && 'placetteSchema' in survey"
        :fields="(survey as PlacetteSurvey).placetteSchema?.fields ?? []"
        :characteristics="placette.characteristics ?? {}"
      />
    </div>

    <div>
      <template v-for="(section, si) in sections" :key="`${si}-sections`">
        <!-- En-tête de page (seulement quand il y a plusieurs pages) -->
        <div
          v-if="section.pageNumber !== null"
          class="flex items-center justify-between gap-2 border-b-[8px] border-slate-200 px-4 py-2"
        >
          <h2 class="fr-h6 mb-0!">{{ si + 1 }}. {{ section.title }}</h2>
          <div
            v-if="showValidation && section.errorCount > 0"
            class="flex items-center gap-2 shrink-0"
          >
            <span class="fr-error-text fr-text--sm">
              {{ section.errorCount }}
              erreur{{ section.errorCount > 1 ? "s" : "" }}
            </span>
            <DsfrButton
              size="small"
              tertiary
              @click="emit('goToPage', section.pageNumber!)"
              label="Modifier"
            />
          </div>
        </div>

        <div class="bg-blue-france-975 pb-4">
          <div class="mx-2 bg-white px-4 py-2 rounded">
            <!-- Champs de la section -->
            <FieldSummary
              v-for="field in section.fields"
              :key="field.id"
              :field="field"
              :data="resolvedData"
              :show-validation="showValidation"
              :validation-error="validationErrors[field.id]"
            />
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
#placette-info-accordion {
  box-sizing: border-box;
}
</style>
