import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Configuration Vite : le frontend est exposé sur le port 5173 (dev, preview et Docker).
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
  },
  preview: {
    host: true,
    port: 5173,
  },
});
