<script setup lang="ts">
import {
  IonPage,
  IonHeader,
  IonToolbar,
  IonContent,
  IonTitle,
  IonButtons,
  IonBackButton,
} from "@ionic/vue"
import { useSurveysStore } from "../../stores/surveys"
import { useRoute } from "vue-router"
import PlacetteCard from "./PlacetteCard.vue"

const emit = defineEmits<{ select: [id: number] }>()

const route = useRoute()
const surveyId = route.params.id as string

const surveysStore = useSurveysStore()
const placetteSurvey = surveysStore.getPlacetteSurveyById(parseInt(surveyId))
</script>

<template>
  <ion-page>
    <ion-header>
      <ion-toolbar>
        <ion-buttons slot="start">
          <ion-back-button default-href="/" />
        </ion-buttons>
        <ion-title class="box-border!">{{ placetteSurvey?.title }}</ion-title>
      </ion-toolbar>
    </ion-header>
    <ion-content class="ion-padding">
      <h1 class="fr-h4">
        <v-icon name="ri-road-map-fill"></v-icon>
        Placettes
      </h1>
      <!-- <div class="mb-4">
        <DsfrButton
          label="Créer une placette"
          secondary
          size="sm"
          icon="ri-add-line"
        />
      </div> -->
      <div class="grid grid-cols-1 gap-2! text-left">
        <PlacetteCard
          :placette="placette"
          :placetteSurvey="placetteSurvey"
          v-for="placette in placetteSurvey?.placettes || []"
          :key="placette.id"
        />
      </div>
    </ion-content>
  </ion-page>
</template>

<style scoped>
ion-content::part(background) {
  background: #fff;
}
</style>
