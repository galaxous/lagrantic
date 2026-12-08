# Scenario 3: Adding a Remote Local LLM Worker

Attach a separate machine with GPU/RAM (`llm` worker) to the central gateway's fallback chain over Tailscale without restarting the gateway.

## 1. Start Local Model Server on the Worker

Start Ollama on the worker machine bound to its Tailscale interface and pull a model:

```bash
ollama pull qwen2.5:14b
```

## 2. Add the Worker Dynamically to the Gateway Chain

```bash
lagrant models add worker-qwen \
  --tier local \
  --runtime ollama \
  --model qwen2.5:14b \
  --api-base http://<worker-tailscale-ip>:11434 \
  --concurrency 2
```

## 3. Test & Reorder

```bash
lagrant models test worker-qwen
lagrant models reorder worker-qwen gemini-flash openrouter-free
```
