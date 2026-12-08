# Başlangıç (`lagrantic`)

**lagrantic** (`lagrant` CLI, `magent` alias'ı desteklenir), macOS, Linux/Raspberry Pi ve Windows cihazlarını **Tailscale** ağı üzerinde birbirine bağlayarak tek bir **merkezi LLM gateway + ortak graph hafıza + agent köprüsü** haline getiren sistemdir.

## Roller

| Rol | Ne yapar |
| --- | --- |
| `gateway` | OpenAI uyumlu `/v1/chat/completions`, fallback zinciri, bütçe/kota yönetimi, SQLite graph memory, hook API'leri ve HTTP MCP (`/mcp/`). Arka plan servisi olarak çalışır. |
| `llm` | Yerel model sunucusu (varsayılan Ollama; `llama.cpp`, `vLLM`, `LM Studio` desteklenir). |
| `client` | Başka node'lara istek ve hook gönderen taraf: `lagrant` CLI, Python SDK, yerel stdio MCP server, IDE hook'ları. |

## Hızlı Kurulum

```bash
# Gateway kurulumu (Linux / macOS)
curl -fsSL https://github.com/galaxous/middle-agentic/releases/latest/download/install.sh | sh -s -- --role gateway

# İstemci kurulumu
curl -fsSL https://github.com/galaxous/middle-agentic/releases/latest/download/install.sh | sh
```
