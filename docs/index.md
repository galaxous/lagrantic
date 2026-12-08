---
layout: home

hero:
  name: lagrantic
  text: Personal Agentic Network Gateway
  tagline: Centralized LLM fallback chain, shared graph memory, budget controls, CLI (lagrant), SDK, and MCP server over Tailscale.
  image:
    src: /logo.svg
    alt: lagrantic logo
  actions:
    - theme: brand
      text: Get Started
      link: /guide/getting-started
    - theme: alt
      text: CLI Commands
      link: /commands/README
    - theme: alt
      text: Scenarios
      link: /guide/scenario-vps-gateway
    - theme: alt
      text: Operations
      link: /operations/README

features:
  - title: Smart Fallback Chain
    details: Tries free cloud tiers (Gemini, OpenRouter), local LLMs (Ollama, vLLM, llama.cpp), and paid tiers in order—managing cooldowns, daily caps, and concurrency limits.
  - title: Shared Graph Memory
    details: SQLite WAL + FTS5/BM25 shares decisions and facts across all IDE and agent tools (Cursor, Claude Code, Codex, Antigravity, Continue).
  - title: Budget & Security
    details: Scoped per-client Bearer keys, daily USD budgets, estimated in-flight cost reservation, and OS Keychain/DPAPI secret storage.
  - title: Redundant Backups
    details: WAL-safe online SQLite snapshots on a running gateway, integrity_check verification, rotation, and local/remote mirror replication.
---
