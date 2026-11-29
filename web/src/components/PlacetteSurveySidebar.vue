<script setup lang="ts">
import { computed } from "vue"

type Section = "json_schema" | "placette_schema" | "placettes"

const props = defineProps<{ activeSection: Section }>()

const menuItems = computed(() => [
  {
    text: "Champs à remplir",
    to: "#json_schema",
    active: props.activeSection === "json_schema",
  },
  {
    text: "Champs persistents",
    to: "#placette_schema",
    active: props.activeSection === "placette_schema",
  },
  {
    text: "Placettes",
    to: "#placettes",
    active: props.activeSection === "placettes",
  },
])
</script>

<template>
  <DsfrSideMenu :menuItems="menuItems" />
</template>
