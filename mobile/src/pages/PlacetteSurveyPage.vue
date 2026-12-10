<script setup lang="ts">
import { computed, nextTick, ref, watch, onMounted, onUnmounted } from "vue"
import { useRoute, onBeforeRouteLeave } from "vue-router"
import { useSurveysStore } from "../stores/surveys"
import { useToastStore } from "../stores/toast"

const toast = useToastStore()

import {
  IonPage,
  IonHeader,
  IonToolbar,
  IonContent,
  IonButtons,
  IonBackButton,
  IonButton,
  IonIcon,
  IonTitle,
  useIonRouter,
  alertController,
} from "@ionic/vue"
import { trashOutline } from "ionicons/icons"
import SurveyRenderer from "@shared-components/SurveyRenderer.vue"
import SurveySummary from "../components/SurveySummary.vue"
import MapField from "../components/MapField.vue"
import { useResponsesStore } from "../stores/responses"
import { storeToRefs } from "pinia"
import { useVocabulariesStore } from "../stores/vocabularies"
import {
  saveImagesToFilesystem,
  resolveLocalImageSrc,
} from "../utils/imageStorage"
import { Capacitor } from "@capacitor/core"
import { captureImage } from "../utils/camera"
import FieldSummary from "../components/FieldSummary.vue"

const captureImageFn = Capacitor.isNativePlatform() ? captureImage : undefined
import { validateResponse } from "@shared-utils/validateField"
import { evaluateCondition } from "@shared-utils/survey"

const placeteInfoAccordion = ref()

const props = defineProps<{
  id?: number
  placetteId?: number
  localId?: string
}>()

const responsesStore = useResponsesStore()
const { vocabularySets } = storeToRefs(useVocabulariesStore())
const currentLocalId = ref<string | undefined>(undefined)
const currentFormData = ref<Record<string, unknown>>({})
const prefillData = ref<Record<string, unknown> | undefined>(undefined)
const dataReady = ref(false)
const showSummary = ref(false)
const targetPage = ref<number | undefined>(undefined)

const goToPage = (page: number) => {
  showSummary.value = false
  targetPage.value = page
  nextTick(() => {
    targetPage.value = undefined
  })
}
const summaryData = ref<Record<string, unknown>>({})
const saving = ref(false)
const forceValidate = ref(false)

// Force validation immediately when a draft is opened (user already saw/filled the form)
watch(prefillData, (val) => {
  if (val) forceValidate.value = true
})
// Force validation when going back from summary (user clicked "Modifier")
watch(showSummary, (val, prev) => {
  if (!val && prev) forceValidate.value = true
})

const summaryHasErrors = computed(() => {
  const fields = survey.value?.jsonSchema?.fields ?? []
  const visibleFieldIds = new Set(
    fields
      .filter(
        (f) =>
          !f.condition || evaluateCondition(f.condition, summaryData.value),
      )
      .map((f) => f.id),
  )
  return (
    Object.keys(validateResponse(fields, summaryData.value, visibleFieldIds))
      .length > 0
  )
})

const router = useIonRouter()
const route = useRoute()
const store = useSurveysStore()

const surveyId = computed(() => props.id ?? Number(route.params.id))
const placetteId = computed(
  () => props.placetteId ?? Number(route.params.placetteId),
)
const survey = computed(() => store.getPlacetteSurveyById(surveyId.value))
const placette = computed(() =>
  survey.value?.placettes?.find((x) => x.id === placetteId.value),
)

// s'il y a un draft avec cet ID on pre-rempli le formulaire
onMounted(async () => {
  await responsesStore.loadFromStorage()
  const draftLocalId =
    props.localId ?? (route.params.localId as string | undefined)

  if (draftLocalId) {
    const existingDraft = responsesStore.getByLocalId(draftLocalId)
    if (existingDraft) {
      currentLocalId.value = existingDraft.localId
      prefillData.value = existingDraft.data
    }
  }
  dataReady.value = true
  document.addEventListener("ionBackButton", handleHardwareBack)
})

const saveDraftIfNeeded = async () => {
  if (Object.keys(currentFormData.value).length === 0) return
  const schema = survey.value?.jsonSchema
  const data = schema
    ? await saveImagesToFilesystem(currentFormData.value, schema)
    : currentFormData.value
  const localId = await responsesStore.upsertPlacetteDraft(
    surveyId.value,
    survey.value?.title ?? "",
    placetteId.value,
    data,
    currentLocalId.value,
  )
  currentLocalId.value = localId
}

const handleFormChange = (data: Record<string, unknown>) => {
  currentFormData.value = data
}

const onSurveyDone = (data: Record<string, unknown>) => {
  currentFormData.value = data
  summaryData.value = data
  showSummary.value = true
}

const isPromptShowing = ref(false)
const confirmedLeave = ref(false)

const showLeavePrompt = async (): Promise<boolean> => {
  if (Object.keys(currentFormData.value).length === 0) return true
  if (isPromptShowing.value) return true

  return new Promise<boolean>((resolve) => {
    isPromptShowing.value = true
    alertController
      .create({
        header: "Quitter l'observation ?",
        buttons: [
          {
            text: "Continuer la saisie",
            role: "cancel",
            handler: () => {
              isPromptShowing.value = false
              resolve(false)
            },
          },
          {
            text: "Enregistrer en brouillon",
            handler: async () => {
              await saveDraftIfNeeded()
              isPromptShowing.value = false
              resolve(true)
            },
          },
          {
            text: "Abandonner",
            role: "destructive",
            handler: () => {
              isPromptShowing.value = false
              resolve(true)
            },
          },
        ],
      })
      .then((alert) => alert.present())
  })
}

onBeforeRouteLeave(async () => {
  if (confirmedLeave.value) return undefined
  const canLeave = await showLeavePrompt()
  return canLeave ? undefined : false
})

const handleHardwareBack = (ev: Event) => {
  ;(ev as CustomEvent).detail.register(100, async () => {
    const canLeave = await showLeavePrompt()
    if (canLeave) {
      confirmedLeave.value = true
      router.back()
    }
  })
}

onUnmounted(() => {
  document.removeEventListener("ionBackButton", handleHardwareBack)
})

const confirmDelete = async () => {
  const hasDraft = !!currentLocalId.value
  const alert = await alertController.create({
    header: hasDraft
      ? "Supprimer l'observation en cours ?"
      : "Abandonner l'observation ?",
    message: hasDraft
      ? "Cette observation sera définitivement supprimée."
      : "Les données saisies ne seront pas sauvegardées.",
    buttons: [
      { text: "Continuer la saisie", role: "cancel" },
      {
        text: hasDraft ? "Supprimer" : "Abandonner",
        role: "destructive",
        handler: async () => {
          if (hasDraft) {
            await responsesStore.deleteDraft(currentLocalId.value!)
          }
          confirmedLeave.value = true
          router.navigate(
            { name: "PlacetteListPage", params: { id: surveyId.value } },
            "back",
            "replace",
          )
        },
      },
    ],
  })
  await alert.present()
}

const saveResponse = async (data: Record<string, unknown>) => {
  saving.value = true
  try {
    currentFormData.value = data

    const schema = survey.value?.jsonSchema
    const draftData = schema ? await saveImagesToFilesystem(data, schema) : data

    const localId = await responsesStore.upsertPlacetteDraft(
      surveyId.value,
      survey.value?.title ?? "",
      placetteId.value,
      draftData,
      currentLocalId.value,
    )

    currentLocalId.value = localId
    const success = await responsesStore.submitResponse(localId)

    if (success) {
      toast.show("Votre réponse a été envoyée", "success")
    } else {
      toast.show(
        "Votre réponse a été sauvegardée localement et sera envoyée dès que possible",
      )
    }
    confirmedLeave.value = true
    router.navigate(
      { name: "PlacetteListPage", params: { id: surveyId.value } },
      "back",
      "replace",
    )
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <ion-page>
    <ion-header>
      <ion-toolbar>
        <ion-title>{{ survey?.title }}</ion-title>
        <ion-buttons slot="start">
          <ion-back-button
            :default-href="`/enquete-a-placettes/${surveyId}/placettes`"
          />
        </ion-buttons>
        <ion-buttons slot="end">
          <ion-button color="danger" @click="confirmDelete" class="pr-2">
            <ion-icon slot="icon-only" :icon="trashOutline" />
          </ion-button>
        </ion-buttons>
      </ion-toolbar>
    </ion-header>
    <ion-content>
      <div v-if="!survey">Enquête introuvable.</div>
      <div v-else-if="survey && !placette">Placette introuvable.</div>
      <template v-else-if="dataReady">
        <div v-show="!showSummary" class="box-border! p-4!">
          <h1 class="fr-h4">
            <v-icon
              name="ri-map-pin-2-fill"
              scale="1.2"
              class="mb-[2px] mr-1"
            ></v-icon
            >Placette
            {{ placette?.label }}
          </h1>
          <div class="mb-4">
            <DsfrAccordionsGroup
              v-model="placeteInfoAccordion"
              class="border border-[#dddddd]"
            >
              <DsfrAccordion id="info" title="Informations de la placette">
                <div class="px-2">
                  <FieldSummary
                    v-for="field in survey.placetteSchema?.fields ?? []"
                    :key="field.id"
                    :field="field"
                    :data="
                      (placette?.characteristics || {}) as Record<
                        string,
                        unknown
                      >
                    "
                  />
                </div>
              </DsfrAccordion>
            </DsfrAccordionsGroup>
          </div>
          <SurveyRenderer
            :allowSubmit="true"
            :schema="survey.jsonSchema"
            :prefillData="prefillData"
            :forceValidate="forceValidate"
            :vocabularies="vocabularySets"
            :mapComponent="MapField"
            :resolveImagePath="resolveLocalImageSrc"
            :captureImage="captureImageFn"
            :goToPage="targetPage"
            @done="onSurveyDone"
            @change="handleFormChange"
          />
        </div>
        <template v-if="showSummary">
          <SurveySummary
            :survey="survey"
            :data="summaryData"
            @go-to-page="goToPage"
          />
          <div class="flex justify-between p-4">
            <DsfrButton
              label="Modifier"
              secondary
              icon="ri-edit-line"
              :disabled="saving"
              @click="showSummary = false"
            />
            <div class="flex items-center gap-3">
              <DsfrButton
                label="Envoyer"
                :icon="
                  saving
                    ? { name: 'ri-refresh-line', animation: 'spin' }
                    : 'ri-cloud-line'
                "
                :disabled="saving || summaryHasErrors"
                @click="saveResponse(summaryData)"
              />
            </div>
          </div>
        </template>
      </template>
    </ion-content>
  </ion-page>
</template>

<style scoped>
ion-content {
  --padding-top: 0;
  --padding-bottom: var(--ion-safe-area-bottom, 0px);
  --padding-start: 0;
  --padding-end: 0;
}
</style>
