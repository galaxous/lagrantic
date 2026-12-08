---
layout: home

hero:
  name: lagrantic
  text: Kişisel Agentic Network Gateway
  tagline: Tailscale üzerinde merkezi LLM fallback zinciri, ortak graph hafıza, bütçe kontrolü, CLI (lagrant), SDK ve MCP sunucusu.
  image:
    src: /logo.svg
    alt: lagrantic logo
  actions:
    - theme: brand
      text: Başlangıç
      link: /guide/getting-started
    - theme: alt
      text: CLI Komutları
      link: /commands/README
    - theme: alt
      text: Senaryolar
      link: /guide/scenario-vps-gateway
    - theme: alt
      text: Operasyon
      link: /operations/README

features:
  - title: Akıllı Fallback Zinciri
    details: Ücretsiz bulut (Gemini, OpenRouter), yerel LLM (Ollama, vLLM, llama.cpp) ve ücretli modelleri sırayla dener; cooldown, cap ve eşzamanlılık sınırlarını yönetir.
  - title: Ortak Graph Hafıza
    details: SQLite WAL + FTS5/BM25 ile kararları ve gerçekleri tüm IDE ve agent araçları (Cursor, Claude Code, Codex, Antigravity, Continue) arasında paylaşır.
  - title: Bütçe & Güvenlik
    details: İstemci başına kapsamlı Bearer anahtarları, günlük USD bütçesi, tahmini maliyet rezervasyonu ve OS Keychain/DPAPI secret deposu.
  - title: Redundant Yedekleme
    details: Çalışan gateway üzerinde WAL uyumlu online SQLite snapshot, integrity_check doğrulaması, rotasyon ve uzak/yerel mirror kopyalama.
---
