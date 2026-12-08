# IDE, Agent, and SDK Integrations

`lagrantic` lets all your development tools share the same project memory and model fallback chain.

## One-Command Setup (`lagrant integrate`)

```bash
lagrant integrate all --url http://<gateway-tailscale-ip>:8000
```

| Tool | Hook | MCP | Project Rule (`lagrant rules install`) |
| --- | --- | --- | --- |
| **Cursor** | `~/.cursor/hooks.json` | `~/.cursor/mcp.json` | `.cursor/rules/memory.mdc` |
| **Claude Code** | `~/.claude/settings.json` | `~/.claude.json` | `CLAUDE.md` |
| **Codex CLI** | `~/.codex/hooks.json` | `~/.codex/config.toml` | `AGENTS.md` |
| **Antigravity** | `~/.gemini/config/hooks.json` | `~/.gemini/config/mcp_config.json` | `AGENTS.md` |
| **Continue** | — | `.continue/mcpServers/middle-agentic.yaml` | `.continue/rules/middle-agentic-memory.md` |

## Gateway HTTP MCP Endpoint (`/mcp/`)

Use the gateway's MCP server directly without installing Python locally on the client:

```text
URL:     http://<gateway-tailscale-ip>:8000/mcp/
Header:  Authorization: Bearer <key created via lagrant key create>
```

Exposed tools: `ask`, `memory_search`, `memory_record`, `list_nodes`.

## Python SDK

```python
from middle_agentic.client import MiddleAgentClient

with MiddleAgentClient(node="central-gateway", session_id="research") as client:
    result = client.ask("What is the fallback chain?", model="auto")
    print(result.text, result.tier_name, result.model)

    client.record_event("Releases ship every Tuesday", role="fact")
    print(client.context("release day")["context"])
```

## OpenAI-Compatible API

```python
from openai import OpenAI

client = OpenAI(base_url="http://<gateway-tailscale-ip>:8000/v1", api_key="<key>")
reply = client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "Hello"}],
    extra_headers={"X-Session-Id": "workstation-1"},
)
```
