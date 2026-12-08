# Getting Started (`lagrantic`)

**lagrantic** (`lagrant` CLI, with `magent` supported as an alias) connects macOS, Linux/Raspberry Pi, and Windows devices over **Tailscale** into a unified **central LLM gateway, shared graph memory, and agent bridge**.

## Node Roles

| Role | Responsibility |
| --- | --- |
| `gateway` | OpenAI-compatible `/v1/chat/completions`, fallback chain, budget/quota enforcement, SQLite graph memory, hook APIs, and HTTP MCP (`/mcp/`). Runs as a background service. |
| `llm` | Local model server (Ollama by default; `llama.cpp`, `vLLM`, and `LM Studio` supported). |
| `client` | Sends prompts and hooks to other nodes: `lagrant` CLI, Python SDK, local stdio MCP server, and IDE hooks. |

## Quick Install

```bash
# Gateway install (Linux / macOS)
curl -fsSL https://github.com/galaxous/lagrantic/releases/latest/download/install.sh | sh -s -- --role gateway

# Client install
curl -fsSL https://github.com/galaxous/lagrantic/releases/latest/download/install.sh | sh
```
