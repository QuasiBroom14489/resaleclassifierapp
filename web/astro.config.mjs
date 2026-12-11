// @ts-check
import { defineConfig } from 'astro/config';
import react from '@astrojs/react';

export default defineConfig({
  // Two homes: zanenaz.com/resale (Vercel, the default) and GitHub Pages (scripts/deploy-pages.sh sets these).
  site: process.env.SITE ?? 'https://zanenaz.com',
  base: process.env.BASE_PATH ?? '/resale',
  trailingSlash: 'never',
  build: { format: 'file' },
  integrations: [react()],
  vite: {
    worker: { format: 'es' },
  },
});
