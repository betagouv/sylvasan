<route lang="json">
{
  "path": "/enquetes-a-placettes",
  "meta": {
    "authenticationRequired": true,
    "title": "Mes enquêtes à placettes",
    "defaultQueryParams": {
      "page": 1,
      "limit": 10,
      "created_after": "",
      "created_before": "",
      "triage": "-creation_date",
      "organisation": ""
    }
  }
}
</route>

<script setup lang="ts"></script>

<template>
  <div class="fr-container">
    <DsfrBreadcrumb
      :links="[
        { to: '/dashboard', text: 'Dashboard' },
        { text: 'Mes enquêtes à placettes' },
      ]"
    />
  </div>
</template>
