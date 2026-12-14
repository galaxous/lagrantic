import { defineConfig } from 'vitepress'

// GitHub Pages project site: https://galaxous.github.io/lagrantic/
// Override locally: VITEPRESS_BASE=/ npm run docs:dev
const base = process.env.VITEPRESS_BASE || '/lagrantic/'

export default defineConfig({
  title: 'lagrantic',
  description: 'Cross-platform agentic network node: LLM gateway with fallback chain, graph memory, hooks, CLI, SDK and MCP server',
  base,
  cleanUrls: true,
  lastUpdated: true,
  ignoreDeadLinks: [
    /^https?:\/\/localhost/,
    /^\.\.\/\.\.\//,
  ],

  head: [
    ['link', { rel: 'icon', type: 'image/svg+xml', href: `${base}logo.svg` }],
  ],

  themeConfig: {
    logo: '/logo.svg',
    siteTitle: 'lagrantic',
    socialLinks: [
      { icon: 'github', link: 'https://github.com/galaxous/lagrantic' },
    ],
  },

  locales: {
    root: {
      label: 'English',
      lang: 'en',
      themeConfig: {
        nav: [
          { text: 'Guide', link: '/guide/getting-started' },
          { text: 'Commands', link: '/commands/README' },
          { text: 'API', link: '/api/README' },
          { text: 'Operations', link: '/operations/README' },
          { text: 'Changelog', link: '/changelog/README' },
          { text: 'GitHub', link: 'https://github.com/galaxous/lagrantic' },
        ],
        sidebar: {
          '/guide/': [
            {
              text: 'Overview',
              items: [
                { text: 'Getting Started', link: '/guide/getting-started' },
                { text: 'IDE, MCP & SDK Integrations', link: '/guide/integrations' },
              ],
            },
            {
              text: 'Scenarios',
              items: [
                { text: '1. Central Cloud VPS Gateway', link: '/guide/scenario-vps-gateway' },
                { text: '2. Connecting Multiple Clients', link: '/guide/scenario-client-workstations' },
                { text: '3. Remote Local LLM Worker', link: '/guide/scenario-local-llm-worker' },
                { text: '4. Backups & Redundant Mirrors', link: '/guide/scenario-backup-recovery' },
              ],
            },
          ],
          '/commands/': [
            {
              text: 'Commands (lagrant)',
              items: [
                { text: 'All CLI Commands', link: '/commands/README' },
                { text: 'Web & Desktop UI', link: '/commands/ui' },
              ],
            },
          ],
          '/api/': [
            {
              text: 'HTTP API',
              items: [
                { text: 'API Reference', link: '/api/README' },
              ],
            },
          ],
          '/operations/': [
            {
              text: 'Operations',
              items: [
                { text: 'Gateway, Backups & Security', link: '/operations/README' },
              ],
            },
          ],
          '/changelog/': [
            {
              text: 'Changelog',
              items: [
                { text: 'Index', link: '/changelog/README' },
                { text: '2026-12-07 · Backup & OTel pin (v0.9.0)', link: '/changelog/2026-12-07-backup-and-otel-pin' },
                { text: '2026-12-03 · Budget reservation & runtime tiers (v0.8.0)', link: '/changelog/2026-12-03-budget-reservation-and-runtime-tiers' },
                { text: '2026-11-24 · Faz 1 tamamlama (v0.7.0)', link: '/changelog/2026-11-24-faz1-tamamlama' },
              ],
            },
          ],
        },
      },
    },
    tr: {
      label: 'Türkçe',
      lang: 'tr',
      link: '/tr/',
      themeConfig: {
        nav: [
          { text: 'Rehber', link: '/tr/guide/getting-started' },
          { text: 'Komutlar', link: '/tr/commands/README' },
          { text: 'API', link: '/tr/api/README' },
          { text: 'Operasyon', link: '/tr/operations/README' },
          { text: 'Changelog', link: '/changelog/README' },
          { text: 'GitHub', link: 'https://github.com/galaxous/lagrantic' },
        ],
        sidebar: {
          '/tr/guide/': [
            {
              text: 'Genel',
              items: [
                { text: 'Başlangıç', link: '/tr/guide/getting-started' },
                { text: 'IDE, MCP & SDK Entegrasyonları', link: '/tr/guide/integrations' },
              ],
            },
            {
              text: 'Senaryolar',
              items: [
                { text: '1. Merkezi Cloud VPS Gateway', link: '/tr/guide/scenario-vps-gateway' },
                { text: '2. Çoklu İstemci Bağlama', link: '/tr/guide/scenario-client-workstations' },
                { text: '3. Uzak Local LLM Worker', link: '/tr/guide/scenario-local-llm-worker' },
                { text: '4. Yedekleme & Redundant Mirror', link: '/tr/guide/scenario-backup-recovery' },
              ],
            },
          ],
          '/tr/commands/': [
            {
              text: 'Komutlar (lagrant)',
              items: [
                { text: 'Tüm CLI Komutları', link: '/tr/commands/README' },
                { text: 'Web ve Masaüstü Arayüzü', link: '/tr/commands/ui' },
              ],
            },
          ],
          '/tr/api/': [
            {
              text: 'HTTP API',
              items: [
                { text: 'API Referansı', link: '/tr/api/README' },
              ],
            },
          ],
          '/tr/operations/': [
            {
              text: 'Operasyon',
              items: [
                { text: 'Gateway, Yedekleme & Güvenlik', link: '/tr/operations/README' },
              ],
            },
          ],
        },
      },
    },
  },
})
