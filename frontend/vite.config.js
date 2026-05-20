import { defineConfig } from 'vite'
import { svelte } from '@sveltejs/vite-plugin-svelte'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  base: '/outdoor/',
  plugins: [
    svelte(),
    VitePWA({
      injectRegister: null,
      manifest: {
        name: 'Rad & Wandern',
        short_name: 'Touren',
        description: 'Rad- und Wandertouren mit Wetterwarnung',
        theme_color: '#2d6a4f',
        background_color: '#ffffff',
        display: 'standalone',
        orientation: 'portrait',
        start_url: '/outdoor/',
        scope: '/outdoor/',
        icons: [
          { src: '/outdoor/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/outdoor/icon-512.png', sizes: '512x512', type: 'image/png' },
        ],
      },
    }),
  ],
})
