<route lang="json">
{
  "path": "/enquete-a-placettes/:id",
  "meta": {
    "authenticationRequired": true,
    "title": "Enquête"
  }
}
</route>

<script setup lang="ts">
import ProgressSpinner from "../components/ProgressSpinner.vue"

const survey = { title: "as" }
const isFetching = {}
</script>

<template>
  <div class="fr-container">
    <DsfrBreadcrumb
      :links="[
        { to: '/dashboard', text: 'Dashboard' },
        { to: '/enquetes', text: 'Enquêtes' },
        { text: `Enquête « ${survey?.title || ''} »` },
      ]"
    />
    <div v-if="isFetching" class="flex justify-center my-20">
      <ProgressSpinner />
    </div>
    <div v-else-if="survey" class="mb-4"></div>
  </div>
</template>
