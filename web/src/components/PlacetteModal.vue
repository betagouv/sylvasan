<script setup lang="ts">
import { computed } from "vue"
import type { Placette, SurveySchema } from "@shared-types/survey"
import { resolveFieldValue, flattenFields } from "@shared-utils/survey"
import { useRootStore } from "../stores/root"
import LatLonDisplay from "./LatLonDisplay.vue"

const opened = defineModel()

const props = defineProps<{
  placette: Placette
  placetteSchema?: SurveySchema | null
}>()

const store = useRootStore()

const characteristicItems = computed(() => {
  const fields = props.placetteSchema
    ? flattenFields(props.placetteSchema.fields)
    : []

  // vocabularyDetails contient les sets complets (avec entrées), contrairement à
  // store.vocabularies qui ne contient que id/code/name (endpoint /me/).
  const vocabsWithEntries = Object.values(store.vocabularyDetails)

  return Object.entries(
    props.placette.characteristics as Record<string, unknown>,
  ).map(([key, raw]) => {
    const field = fields.find((f) => f.id === key)
    return {
      label: field?.label ?? key,
      value: field
        ? resolveFieldValue(field, raw, vocabsWithEntries)
        : raw != null
          ? String(raw)
          : "–",
    }
  })
})
</script>

<template>
  <DsfrModal
    :opened="opened"
    :title="props.placette.label"
    @close="opened = false"
  >
    <div class="p-2 flex border mb-4">
      <code class="grow">
        <v-icon name="ri-road-map-line" class="mr-2" />{{
          props.placette.code
        }}</code
      >
      <LatLonDisplay :lat="placette.lat" :lon="placette.lon" />
    </div>

    <dl v-if="characteristicItems.length" class="mt-4 pl-0!">
      <div
        v-for="item in characteristicItems"
        :key="item.label"
        class="flex gap-2"
      >
        <dt class="font-medium text-gray-600 min-w-32">{{ item.label }}</dt>
        <dd>{{ item.value }}</dd>
      </div>
    </dl>
    <p v-else class="fr-text--sm text-gray-500 mt-4">Aucune caractéristique.</p>
  </DsfrModal>
</template>
