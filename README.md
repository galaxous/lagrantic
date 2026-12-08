<p align="center">
  <img src="assets/logo.svg" alt="lagrantic logo" width="96" height="96" />
</p>

# lagrantic (middle-agentic)

Cross-platform **agentic network node** connecting Windows, Linux (Ubuntu/Debian/Raspberry Pi OS/Fedora/RHEL), and macOS devices over **Tailscale**. Every node installs the same package (`lagrant` CLI; `magent` alias supported) and picks its roles:

| Role | Responsibility |
| --- | --- |
| `gateway` | OpenAI-compatible API (`/v1/chat/completions`), fallback chain, budget & quota controls, SQLite graph memory, hook APIs, and HTTP MCP (`/mcp/`). Runs as a background service. |
| `llm` | Local model server (Ollama by default; `llama.cpp`, `vLLM`, and `LM Studio` supported). |
| `client` | Sends prompts and hooks to other nodes: `lagrant` CLI, Python SDK, local stdio MCP server, and IDE hooks (Cursor, Claude Code, Codex, Antigravity, Continue). |

## Quick Install

```bash
# Gateway (macOS, Linux, Raspberry Pi)
curl -fsSL https://github.com/galaxous/lagrantic/releases/latest/download/install.sh | sh -s -- --role gateway

# Client (macOS, Linux, Raspberry Pi)
curl -fsSL https://github.com/galaxous/lagrantic/releases/latest/download/install.sh | sh
```

## Documentation

Full guides, step-by-step scenarios, CLI reference (`lagrant`), and operations docs are available at:

- **Docs Site:** [https://galaxous.github.io/lagrantic/](https://galaxous.github.io/lagrantic/) (English & Türkçe)
- **Local Development:**
  ```bash
  git clone https://github.com/galaxous/lagrantic.git && cd lagrantic
  python3 -m venv venv && ./venv/bin/pip install -e ".[dev]"
  ./venv/bin/pytest
  ```
