# Başlangıç (`lagrantic`)

**lagrantic** (`lagrant` CLI, `magent` alias'ı desteklenir), macOS, Linux/Raspberry Pi ve Windows cihazlarını Tailscale ağı üzerinden birbirine bağlayan bir **agentic network node** sistemidir.

## Roller

| Rol | Ne yapar |
| --- | --- |
| `gateway` | OpenAI uyumlu `/v1/chat/completions`, fallback zinciri, bütçe/kota yönetimi, SQLite graph memory, hook API'leri ve HTTP MCP (`/mcp/`). |
| `llm` | Yerel model sunucusu (Ollama, llama.cpp, vLLM, LM Studio). |
| `client` | İstek ve hook gönderen taraf: `lagrant` CLI, Python SDK, MCP server, Cursor / Claude Code / Codex / Antigravity / Continue entegrasyonları. |

## Hızlı Kurulum

```bash
# Gateway kurulumu (Linux / macOS)
curl -fsSL https://github.com/galaxous/middle-agentic/releases/latest/download/install.sh | sh -s -- --role gateway

# İstemci kurulumu
curl -fsSL https://github.com/galaxous/middle-agentic/releases/latest/download/install.sh | sh
```
