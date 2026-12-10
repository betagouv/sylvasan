<script setup lang="ts">
import { ref } from "vue"
import type { SurveyField } from "@shared-types/survey"
import FieldSummary from "./FieldSummary.vue"

const { fields, characteristics } = defineProps<{
  fields: SurveyField[]
  characteristics: object
}>()

const placeteInfoAccordion = ref()
</script>

<template>
  <div>
    <DsfrAccordionsGroup
      v-model="placeteInfoAccordion"
      class="border border-[#dddddd]"
    >
      <DsfrAccordion id="info" title="Informations de la placette">
        <div class="px-2">
          <FieldSummary
            v-for="field in fields"
            :key="field.id"
            :field="field"
            :data="characteristics as Record<string, unknown>"
          />
        </div>
      </DsfrAccordion>
    </DsfrAccordionsGroup>
  </div>
</template>
