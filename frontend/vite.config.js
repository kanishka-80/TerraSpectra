import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  build: {
    // MapLibre GL's standalone WebGL vector tile engine exceeds 500 kB even when isolated
    chunkSizeWarningLimit: 1200,
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            {
              name: "deckgl-vendor",
              test: /node_modules[\\/]@?(deck\.gl|luma\.gl|loaders\.gl|math\.gl)/,
            },
            {
              name: "maplibre-vendor",
              test: /node_modules[\\/](maplibre-gl|react-map-gl)/,
            },
            {
              name: "react-vendor",
              test: /node_modules[\\/](react|react-dom|lucide-react)/,
            },
          ],
        },
      },
    },
  },
});
