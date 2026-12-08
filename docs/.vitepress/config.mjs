import { defineConfig } from 'vitepress'

// GitHub Pages project site: https://galaxous.github.io/middle-agentic/
// (Switch to '/lagrantic/' once the GitHub repository is renamed to lagrantic.)
// Override locally: VITEPRESS_BASE=/ npm run docs:dev
const base = process.env.VITEPRESS_BASE || '/middle-agentic/'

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
    nav: [
      { text: 'Guide', link: '/guide/getting-started' },
      { text: 'Commands', link: '/commands/README' },
      { text: 'Operations', link: '/operations/README' },
      { text: 'Changelog', link: '/changelog/README' },
      {
        text: 'GitHub',
        link: 'https://github.com/galaxous/middle-agentic',
      },
    ],

    sidebar: {
      '/guide/': [
        {
          text: 'Genel',
          items: [
            { text: 'Başlangıç', link: '/guide/getting-started' },
            { text: 'IDE, MCP & SDK Entegrasyonları', link: '/guide/integrations' },
          ],
        },
        {
          text: 'Senaryolar',
          items: [
            { text: '1. Merkezi Cloud VPS Gateway', link: '/guide/scenario-vps-gateway' },
            { text: '2. Çoklu İstemci Bağlama', link: '/guide/scenario-client-workstations' },
            { text: '3. Uzak Local LLM Worker', link: '/guide/scenario-local-llm-worker' },
            { text: '4. Yedekleme & Redundant Mirror', link: '/guide/scenario-backup-recovery' },
          ],
        },
      ],
      '/commands/': [
        {
          text: 'Commands (lagrant)',
          items: [
            { text: 'Tüm CLI Komutları', link: '/commands/README' },
          ],
        },
      ],
      '/operations/': [
        {
          text: 'Operations',
          items: [
            { text: 'Gateway, Backup & Security', link: '/operations/README' },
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

    socialLinks: [
      { icon: 'github', link: 'https://github.com/galaxous/middle-agentic' },
    ],
  },
})
