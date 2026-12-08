# IDE, Agent ve SDK Entegrasyonları

`lagrantic`, tüm geliştirme araçlarınızın aynı proje hafızasını ve model zincirini paylaşmasını sağlar.

## Tek Komutla Kurulum (`lagrant integrate`)

```bash
lagrant integrate all --url http://<gateway-tailscale-ip>:8000
```

| Araç | Hook | MCP | Proje Kuralı (`lagrant rules install`) |
| --- | --- | --- | --- |
| **Cursor** | `~/.cursor/hooks.json` | `~/.cursor/mcp.json` | `.cursor/rules/memory.mdc` |
| **Claude Code** | `~/.claude/settings.json` | `~/.claude.json` | `CLAUDE.md` |
| **Codex CLI** | `~/.codex/hooks.json` | `~/.codex/config.toml` | `AGENTS.md` |
| **Antigravity** | `~/.gemini/config/hooks.json` | `~/.gemini/config/mcp_config.json` | `AGENTS.md` |
| **Continue** | — | `.continue/mcpServers/middle-agentic.yaml` | `.continue/rules/middle-agentic-memory.md` |

## Gateway HTTP MCP Endpoint'i (`/mcp/`)

İstemcide yerel Python kurulumuna gerek kalmadan doğrudan gateway'in MCP sunucusunu kullanabilirsiniz:

```text
URL:     http://<gateway-tailscale-ip>:8000/mcp/
Header:  Authorization: Bearer <lagrant key create ile üretilen anahtar>
```

Sunulan araçlar: `ask`, `memory_search`, `memory_record`, `list_nodes`.

## Python SDK

```python
from middle_agentic.client import MiddleAgentClient

with MiddleAgentClient(node="racknerd-gateway", session_id="research") as client:
    result = client.ask("Fallback zinciri nedir?", model="auto")
    print(result.text, result.tier_name, result.model)

    client.record_event("Release her salı çıkar", role="fact")
    print(client.context("release günü")["context"])
```

## OpenAI Uyumlu Kullanım

```python
from openai import OpenAI

client = OpenAI(base_url="http://<gateway-tailscale-ip>:8000/v1", api_key="<anahtar>")
reply = client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "Selam"}],
    extra_headers={"X-Session-Id": "macbook-m4"},
)
```
