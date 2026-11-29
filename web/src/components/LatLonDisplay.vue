<script setup lang="ts">
const { lat, lon } = defineProps<{ lat: number; lon: number }>()

function formatCoord(value: number): string {
  const str = String(value)
  const dot = str.indexOf(".")
  if (dot === -1 || str.length - dot - 1 <= 4) return str
  return str.slice(0, dot + 5) + "…"
}
</script>

<template>
  <div>
    <v-icon name="ri-map-pin-2-line" class="mr-1" />
    <a
      :href="`https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=17/${lat}/${lon}`"
      target="_blank"
      rel="noopener noreferrer"
      class="inline-flex items-center gap-1"
    >
      {{ formatCoord(lat) }}, {{ formatCoord(lon) }}
    </a>
  </div>
</template>
