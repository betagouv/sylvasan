<script setup lang="ts">
import { computed } from "vue"
import type { SurveyField, ImageItem } from "@shared-types/survey"
import SummarySubFields from "./SummarySubFields.vue"
import SummaryImage from "./SummaryImage.vue"
import { resolveFieldValue } from "@shared-utils/survey"
import { useVocabulariesStore } from "../stores/vocabularies"

const { field, data, showValidation, validationError } = defineProps<{
  field: SurveyField
  data?: Record<string, unknown>
  showValidation?: boolean
  validationError?: string
}>()

const { vocabularySets } = useVocabulariesStore()

const resolvedData = computed(() => data ?? {})

const resolveValue = (raw: unknown): string => {
  if (raw === undefined || raw === null) return "—"
  return resolveFieldValue(field, raw, vocabularySets)
}

const isArrayField = computed(() => field?.ui?.widget === "array")
const isObjectField = computed(() => field?.ui?.widget === "object")
const isImageField = computed(() => field?.ui?.widget === "image")
const subFields = computed(() => field?.fields ?? [])

const getObjectValue = (fieldId: string): Record<string, unknown> =>
  (resolvedData.value[fieldId] as Record<string, unknown>) ?? {}
</script>

<template>
  <div>
    <p class="fr-text--sm font-bold text-stone-500 mb-0!">
      {{ field.label }}
    </p>

    <!-- Array field -->
    <template v-if="isArrayField && Array.isArray(resolvedData[field.id])">
      <p
        v-if="!(resolvedData[field.id] as unknown[]).length"
        class="italic mb-0! text-stone-500"
      >
        Non renseigné
      </p>
      <p v-else class="font-medium mb-2! text-stone-500">
        {{ (resolvedData[field.id] as unknown[]).length }} entrée(s) :
      </p>
      <div
        v-for="(item, idx) in resolvedData[field.id] as Record<
          string,
          unknown
        >[]"
        :key="`${field.id}-${idx}`"
        class="border border-slate-200 rounded p-3 mb-2 bg-slate-50"
      >
        <SummarySubFields
          :item="item"
          :sub-fields="subFields"
          :vocabularies="vocabularySets"
          :show-validation="showValidation"
        />
      </div>
    </template>

    <!-- Champ objet (groupe de champs) -->
    <template
      v-else-if="
        isObjectField &&
        resolvedData[field.id] != null &&
        typeof resolvedData[field.id] === 'object' &&
        !Array.isArray(resolvedData[field.id])
      "
    >
      <div class="border border-slate-200 rounded p-3 mb-2 bg-slate-50">
        <SummarySubFields
          :item="getObjectValue(field.id)"
          :sub-fields="subFields"
          :vocabularies="vocabularySets"
          :show-validation="showValidation"
        />
      </div>
    </template>

    <!-- Champ images -->
    <template v-else-if="isImageField && Array.isArray(resolvedData[field.id])">
      <p
        v-if="!(resolvedData[field.id] as unknown[]).length"
        class="italic mb-0! text-stone-500"
      >
        Non renseigné
      </p>
      <SummaryImage v-else :images="resolvedData[field.id] as ImageItem[]" />
    </template>

    <!-- Tous les autres champs -->
    <template v-else>
      <p class="font-medium mb-0!" v-if="resolveValue(resolvedData[field.id])">
        {{ resolveValue(resolvedData[field.id]) }}
      </p>
      <p class="italic mb-0! text-stone-500" v-else>Non renseigné</p>
    </template>

    <p v-if="validationError" class="fr-error-text fr-text--sm mt-1! mb-0!">
      {{ validationError }}
    </p>

    <hr class="p-1! mt-2!" />
  </div>
</template>
