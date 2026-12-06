import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

// Relative base so the built site works from any folder or GitHub/Cloudflare Pages path.
export default defineConfig({
  base: './',
  plugins: [svelte()],
  build: { copyPublicDir: true, chunkSizeWarningLimit: 800 },
});
