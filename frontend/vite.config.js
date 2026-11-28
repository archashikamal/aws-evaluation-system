import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Vite config: React plugin + Tailwind CSS v4 plugin. Dev server runs on 5173.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { port: 5173 },
});
