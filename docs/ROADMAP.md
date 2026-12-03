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
- [ ] **Tek komutlu / tek tıklı VPS kurulum akışı** (`gateway`-only profil: `llm` rolü kapalı, 2.5 GB RAM için hafif systemd servisi, Tailscale katılımı, UFW/firewall yalnızca tailnet'ten `:8000`).
- [ ] **Mevcut Mac gateway verilerinin taşınması:** Eski Mac gateway'deki `agent_memory.db`, anahtarlar ve yapılandırmanın RackNerd'e güvenli aktarımı.
- [ ] **İki Mac'in `client` rolüne geçirilmesi:** Eski gateway servisinin Mac'te kapatılıp her iki MacBook'un da RackNerd gateway'e `magent client-setup` ile bağlanması.
- [ ] **Canlı model doğrulaması:** RackNerd üzerinde `magent models test <katman>` ile bulut model kimlikleri ve fiyatlarının doğrulanması.

### 2. Redundant Yedekleme Planı (DB & Gateway State)
- [ ] **SQLite online backup komutu** (`magent backup create|restore|status` — WAL uyumlu `sqlite3.Connection.backup()` ile kesintisiz tutarlı snapshot).
- [ ] **Otomatik zamanlanmış yedekleme** (systemd timer / cron) ve **çoklu hedef (redundancy)**:
  - Yerel rotasyonlu kopya (son N gün),
  - Uzak hedef senkronizasyonu (Tailscale üzerindeki Mac'e rsync/pull veya S3/R2/Backblaze B2 / Google Drive şifreli kopya).
- [ ] **Yedek doğrulama ve geri yükleme testi** (`PRAGMA integrity_check` + tatbikat).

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
