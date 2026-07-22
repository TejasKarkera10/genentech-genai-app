import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// base is set for GitHub Pages project-site hosting; override with
// VITE_BASE=/ for local root serving.
export default defineConfig({
  base: process.env.VITE_BASE ?? "/genentech-genai-app/",
  plugins: [react()],
  test: {
    environment: "node",
  },
});
