import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// Built into the Python package so FastAPI serves it on the same origin under /ui/.
export default defineConfig({
  base: "/ui/",
  plugins: [react()],
  build: { outDir: "../flare/web/dist", emptyOutDir: true, sourcemap: false, assetsInlineLimit: 0 },
  server: { proxy: { "^/(health|scan|results|benchmark|recommendations)": "http://127.0.0.1:8000" } },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./tests/setup.ts"],
    include: ["tests/**/*.test.tsx", "tests/**/*.test.ts"],
    exclude: ["e2e/**", "node_modules/**"],
  },
});
