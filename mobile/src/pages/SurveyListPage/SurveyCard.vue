<script setup lang="ts">
import type { Survey, PlacetteSurvey } from "@shared-types/survey"

const { survey } = defineProps<{
  survey: Survey | PlacetteSurvey
}>()

const emit = defineEmits(["select"])
</script>

<template>
  <DsfrTile :title="survey.title" @click="emit('select')">
    <template #header v-if="(survey as any).kind === 'placette'">
      <v-icon name="ri-road-map-fill" color="#999" scale="0.8" class="mr-1" />
      <span class="fr-text--xs font-medium text-stone-400">Placettes</span>
    </template>
  </DsfrTile>
</template>

<style scoped>
div :deep(.fr-tile__header) {
  position: absolute;
  top: 3px;
  left: 8px;
}
div :deep(.fr-tile__title) {
  margin-bottom: 0;
  margin-top: 0.5rem;
}
</style>
