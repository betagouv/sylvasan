<script setup lang="ts">
import type { Placette, PlacetteSurvey } from "@shared-types/survey"
import { useRouter } from "vue-router"

const router = useRouter()

const { placette, placetteSurvey } = defineProps<{
  placette: Placette
  placetteSurvey: PlacetteSurvey
}>()

const openPlacette = () => {
  router.push({
    name: "PlacetteSurveyPage",
    params: { id: placetteSurvey.id, placetteId: placette.id },
  })
}
</script>

<template>
  <div class="border border-slate-200 p-4 bg-white flex" @click="openPlacette">
    <div class="grow">
      <div class="mb-2"><!-- Badge container --></div>
      <h2 class="fr-h6 mb-2!">{{ placette.label }}</h2>

      <div class="mt-2">
        <div class="flex">
          <v-icon icon="ri-map-pin-2-line" scale="0.9" class="mt-[3px] mr-2" />
          <p class="mb-0! fr-text--sm text-stone-600">
            {{ placette.commune ? `${placette.commune.codeInsee} - ${placette.commune.nom}` : '' }}
          </p>
        </div>
      </div>
    </div>
    <div class="flex items-center">
      <v-icon name="ri-arrow-right-line"></v-icon>
    </div>
  </div>
</template>

<style scoped>
h2 {
  color: var(--text-action-high-blue-france);
}
</style>
