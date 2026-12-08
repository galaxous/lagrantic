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
      { text: 'Roadmap', link: '/ROADMAP' },
      { text: 'Changelog', link: '/changelog/README' },
      {
        text: 'GitHub',
        link: 'https://github.com/galaxous/middle-agentic',
      },
    ],

    sidebar: {
      '/guide/': [
        {
          text: 'Guide',
          items: [
            { text: 'Getting started', link: '/guide/getting-started' },
            { text: 'IDE, MCP & SDK Integrations', link: '/guide/integrations' },
          ],
        },
      ],
      '/commands/': [
        {
          text: 'Commands',
          items: [
            { text: 'CLI Reference (lagrant)', link: '/commands/README' },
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
