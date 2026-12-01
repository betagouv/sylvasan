import { defineConfig } from "vitest/config"
import path from "path"

// Si besoin de tester des composants Vue dans un environnement
// browser (donc avec window, document, etc), le document de test
// doit avoir en première ligne le commentaire :
// `@vitest-environment jsdom`

export default defineConfig({
  resolve: {
    alias: {
      "@shared-types": path.resolve(import.meta.dirname, "../shared/types"),
      "@shared-utils": path.resolve(import.meta.dirname, "../shared/utils"),
      "@shared-components": path.resolve(import.meta.dirname, "../shared/components"),
    },
  },
  test: {
    environment: "node",
    globals: true,
  },
})
