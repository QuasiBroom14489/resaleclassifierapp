// @ts-check
import { defineConfig } from 'astro/config';
import react from '@astrojs/react';

export default defineConfig({
  site: 'https://resale.zanenaz.com',
  integrations: [react()],
  vite: {
    worker: { format: 'es' },
  },
});
