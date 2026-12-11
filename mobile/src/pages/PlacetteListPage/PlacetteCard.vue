<script setup lang="ts">
import { DsfrCard } from "@gouvminint/vue-dsfr"
import type { Placette, PlacetteSurvey } from "@shared-types/survey"

const { placette, placetteSurvey } = defineProps<{
  placette: Placette
  placetteSurvey: PlacetteSurvey
}>()
</script>

<template>
  <DsfrCard
    :title="placette.label"
    detailIcon="ri-map-pin-2-line"
    :detail="`${placette.commune?.codeInsee} - ${placette.commune?.nom}`"
    :link="{
      name: 'PlacetteSurveyPage',
      params: { id: placetteSurvey.id, placetteId: placette.id },
    }"
    size="sm"
  >
  </DsfrCard>
</template>
