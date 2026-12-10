// @ts-check
import { defineConfig } from 'astro/config';
import react from '@astrojs/react';

export default defineConfig({
  site: 'https://zanenaz.com',
  base: '/resale',
  trailingSlash: 'never',
  build: { format: 'file' },
  integrations: [react()],
  vite: {
    worker: { format: 'es' },
  },
});
