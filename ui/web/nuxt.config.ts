export default defineNuxtConfig({
  ssr: false,
  devtools: { enabled: false },
  compatibilityDate: '2024-11-01',
  app: {
    head: {
      title: 'Lagrantic',
    },
  },
  nitro: {
    output: {
      publicDir: '../server/web',
    },
  },
  vite: {
    server: {
      proxy: {
        '/api': 'http://127.0.0.1:4178',
      },
    },
  },
})
