# Senaryo 3: Uzak Local LLM Worker Ekleme

Gateway'den ayrı, güçlü GPU/RAM'e sahip bir makineyi (`llm` worker) Tailscale üzerinden merkezi gateway zincirine dinamik olarak ekleme adımları.

## 1. Worker Makinede Yerel Model Sunucusu

Worker makinede Ollama'yı Tailscale arayüzünden erişilebilir şekilde başlatın ve modeli indirin:

```bash
ollama pull qwen2.5:14b
```

## 2. Gateway Zincirine Dinamik Ekleme (Yeniden Başlatmadan)

```bash
lagrant models add worker-qwen \
  --tier local \
  --runtime ollama \
  --model qwen2.5:14b \
  --api-base http://<worker-tailscale-ip>:11434 \
  --concurrency 2
```

## 3. Test ve Sıralama

```bash
lagrant models test worker-qwen
lagrant models reorder worker-qwen gemini-flash openrouter-free
```
