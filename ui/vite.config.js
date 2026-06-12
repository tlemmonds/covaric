import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The built bundle is served by FastAPI from the same origin as the API
// (see COVARIC_STATIC_DIR), so the client uses relative request paths and no
// CORS is needed. Set VITE_API_URL only when running the dev server against a
// remote API.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, host: true },
  build: { outDir: "dist" },
});
