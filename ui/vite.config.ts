import { defineConfig } from "vite";
import solid from "vite-plugin-solid";
import { transform } from "../scripts/i18n.cjs";

export default defineConfig({
  // Languages: the window's English text goes through t() (scripts/i18n.cjs), so it shows in the chosen language.
  plugins: [{ name: "datum-i18n", enforce: "pre", transform: (code: string, id: string) => { const r = /[\\/]ui[\\/]src[\\/][^\\/]+\.tsx$/.test(id) ? transform(id, code) : null; return r ? { code: r, map: null } : null; } }, solid()],
  base: "./",
  build: { outDir: "dist", emptyOutDir: true, target: "es2022", chunkSizeWarningLimit: 900 },
});
