# middle-agentic · Kişisel Agentic Network Yol Haritası

Bu belge, kişisel Tailscale ağı üzerindeki yeni topolojiyi ve sıradaki geliştirme/kurulum görevlerini toplar.

## Hedef Topoloji

```mermaid
flowchart LR
    subgraph clients [İstemciler - Tailscale]
        mac1["MacBook #1 (client)"]
        mac2["MacBook #2 (client)"]
    end
    subgraph vps [RackNerd VPS · 2.5 GB RAM · Merkezi Gateway]
        gw["middle-agentic Gateway :8000"]
        db[("agent_memory.db + usage + keys")]
        backup["Redundant Yedekleme"]
        hermes_tmp["Hermes + Telegram (ilk test)"]
    end
    subgraph workers [Local LLM Supporter Node'ları · TODO]
        minipc["Mini PC (16 GB RAM) · Ollama / vLLM"]
        other_llm["İleride: 2.+ Local LLM Node"]
    end
    cloud["Bulut Sağlayıcılar (Gemini / OpenRouter / OpenAI / Anthropic)"]

    mac1 -->|"Tailscale + Bearer"| gw
    mac2 -->|"Tailscale + Bearer"| gw
    gw --> db
    db --> backup
    gw -->|"fallback / routing"| cloud
    gw -->|"Tailscale · runtime local tiers"| minipc
    gw -.->|"multi-local-LLM"| other_llm
```

### Temel İlkeler
- **Güvenlik:** Tüm node iletişimi Tailscale tailnet içinde; her istemci/worker için kapsamlı (`scopes`), süreli ve kotalı Bearer anahtarları; secret'lar OS deposunda/şifreli.
- **Akışkanlık ve Sıkışmama:** Katman bazlı `max_concurrency`, `queue_wait`, `cooldown_seconds`, `daily_request_cap` ve tahmini bütçe rezervasyonu ile tek bir yavaş/tıkalı node ağı kilitlemez.
- **Merkezi Veri + Yedeklilik:** Tüm hafıza, kullanım ve anahtar veritabanı RackNerd gateway üzerinde yaşar; otomatik yedekleme ile veri kaybı önlenir.

---

## TODO Listesi

### 1. RackNerd VPS (2.5 GB RAM) — Tek Komutla Merkezi Gateway Kurulumu
- [x] **VPS gateway-only kurulumu:** `racknerd-gateway` (`100.123.100.108:8000`), `roles: [gateway]`, `systemd --user` + `linger`, UFW yalnızca `tailscale0` -> `8000`.
- [x] **Mevcut Mac gateway verilerinin taşınması:** `agent_memory.db` (462 node, 573 edge, 14 oturum) ve 4 bulut sağlayıcı anahtarı (`chmod 600`) RackNerd'e aktarıldı.
- [ ] **İki Mac'in `client` rolüne geçirilmesi:** MacBook #1 (`macbook-m4`) `client` rolüne geçirildi ve doğrulandı; MacBook #2 geçişi bekliyor.
- [ ] **Canlı model doğrulaması:** RackNerd üzerinde `magent models test <katman>` ile bulut model kimlikleri ve fiyatlarının doğrulanması.

### 2. Redundant Yedekleme Planı (DB & Gateway State)
- [x] **SQLite online backup komutu** (`magent backup create|list|verify|restore` — WAL uyumlu `sqlite3.Connection.backup()`, `PRAGMA integrity_check`, gzip + SHA-256 + `--mirror`).
- [x] **Otomatik zamanlanmış yedekleme** (`magent backup schedule` — `systemd --user` `magent-backup.timer`, günlük, son 14 yedek).
- [ ] **Uzak hedef senkronizasyonu (`--mirror`):** Tailscale üzerindeki Mac'e veya bulut deposuna (R2/S3/Drive) ikinci kopya eklenmesi.

### 3. Local LLM Supporter & Multi-Local-LLM Mimarisi (Mini PC — 16 GB RAM, henüz gelmedi)
- [ ] **Ayrık `llm`-only node kurulum profili:** Mini PC'de yalnızca Ollama/vLLM + Tailscale dinleme (gateway çalıştırmadan, yalnızca tailnet IP'sine bağlı güvenli erişim).
- [ ] **Çoklu Local LLM node desteği (Multi-Local-LLM):**
  - Gateway'den birden fazla uzak `local` katmanının dinamik eklenmesi/çıkarılması (temeli `magent models add --api-base ...` ile atıldı).
  - Node sağlık takibi ve otomatik yük dengeleme / fallback (bir local LLM node doluysa veya kapalıysa diğer local node'a ya da buluta akışkan geçiş).
  - İsteğe bağlı Tailscale tabanlı `llm`-only worker keşfi (`magent nodes` içinde local LLM worker'ların görünmesi).

### 4. Hermes + Telegram Akışı ve Yönetimi
- [ ] **RackNerd üzerinde Hermes + Telegram ilk test kurulumu** (gateway ile aynı makinede, düşük RAM ayak iziyle).
- [ ] **`middle-agentic` içinde Hermes & Telegram yönetim kolaylığı:**
  - `magent` CLI üzerinden konfigürasyon, bot token / secret yönetimi (`magent token`), servis durumu (`start/stop/restart/logs`) ve gateway'e bağlantı (özel scoped API key + bütçe limiti).
- [ ] **Mini PC geldikten sonra taşıma:** Hermes + Telegram akışının Mini PC'ye taşınması ve RackNerd gateway üzerinden bulut/yerel hibrit model kullanımı.
