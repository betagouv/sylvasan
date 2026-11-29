import { computed, toValue } from "vue"
import type { MaybeRefOrGetter } from "vue"
import { useRoute } from "vue-router"

export function usePagination(
  count: MaybeRefOrGetter<number | undefined>,
  limit: MaybeRefOrGetter<number>,
) {
  const route = useRoute()

  const totalPages = computed(() => {
    const c = toValue(count)
    const l = toValue(limit)
    return c ? Math.ceil(c / l) : 0
  })

  const pages = computed(() =>
    Array.from({ length: totalPages.value }, (_, i) => ({
      label: String(i + 1),
      title: `Page ${i + 1}`,
      href: `${route.path}?page=${i + 1}`,
    })),
  )

  return { totalPages, pages }
}
