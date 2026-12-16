# Gateway HTTP API Referansı

`lagrantic` gateway, `8000` portu üzerinden OpenAI uyumlu bir HTTP API sunar (çalışan herhangi bir gateway'de `/docs` adresinde Swagger UI, `/redoc` adresinde ReDoc mevcuttur).

`GET /health` dışındaki tüm uçlar `Authorization: Bearer <anahtar>` gerektirir.

## Temel ve Sohbet Uçları

| Metot | Yol | Kapsam | Açıklama |
| --- | --- | --- | --- |
| `GET` | `/health` | — | Node adı, roller, katman durumu ve hafıza istatistikleri. |
| `GET` | `/v1/models` | `models` | Aktif katmanlar ve `auto`. |
| `POST` | `/v1/chat/completions` | `models` | OpenAI uyumlu sohbet (`stream: true` desteklenir). |

**İstek Başlıkları:** `X-Session-Id`, `X-Memory: off`, `X-Job`, `X-Budget-USD`.  
**Yanıt Başlıkları:** `X-Gateway-Node`, `X-Gateway-Tier-Name`, `X-Gateway-Tier`, `X-Gateway-Model`, `X-Gateway-Session`, `X-Gateway-Attempts`, `X-Gateway-Budget` (`ok` | `downgraded` | `blocked`).

## Graph Hafıza ve Hook'lar

| Metot | Yol | Kapsam | Açıklama |
| --- | --- | --- | --- |
| `POST` | `/v1/memory/context` | `memory:read` | Güncel, önemli ve FTS5 eşleşen düğümleri getirir. |
| `POST` | `/v1/memory/events` | `memory:write` | Yeni düğüm kaydeder (`decision`, `fact`, `note`, `user`, `assistant`). |
| `POST` | `/v1/memory/forget` | `memory:delete` | Eşleşen düğümleri gizler (varsayılan `dry_run: true`). |
| `GET` | `/v1/memory/sessions` | `memory:read` | Hafıza oturumlarını listeler. |
| `GET` | `/v1/memory/sessions/{id}` | `memory:read` | Oturumun düğüm ve kenar grafını döner. |
| `POST` | `/v1/hooks/{tool}/{event}` | `memory:read` / `write` | Cursor, Claude Code, Codex ve Antigravity için yerel hook adaptörü. |
| `*` | `/mcp/` | `models` / `memory:*` | Streamable HTTP MCP sunucusu (`ask`, `memory_search`, `memory_record`, `list_nodes`). |

## Yönetim (`admin` kapsamı gerekir)

| Metot | Yol | Açıklama |
| --- | --- | --- |
| `GET` | `/admin/usage?by=tier\|key\|job\|day&days=1` | Kullanım ve harcama raporu. |
| `GET` | `/admin/budget[?key=AD]` | Genel veya anahtar bazlı günlük bütçe, harcama ve `reserved_usd`. |
| `PUT` / `DELETE` | `/admin/budget` | Genel günlük bütçeyi canlı değiştirir veya sıfırlar. |
| `PUT` | `/admin/keys/{name}/budget` | Anahtara özel günlük bütçeyi ayarlar veya temizler. |
| `GET` | `/admin/models` | Tüm katmanları, sırayı, fiyatları, `in_flight` ve durumu listeler. |
| `POST` | `/admin/models` | Yeniden başlatmadan çalışma zamanında yeni katman ekler. |
| `PATCH` | `/admin/models/{name}` | Katman alanlarını günceller (`enabled`, `model`, `timeout`, `price_in/out`, `max_concurrency`, `queue_wait`). |
| `DELETE` | `/admin/models/{name}[?remove=true]` | Override'ı sıfırlar veya çalışma zamanında eklenen katmanı siler. |
| `PUT` / `DELETE` | `/admin/models/order` | Katman sırasını değiştirir veya sıfırlar. |
| `POST` | `/admin/models/{name}/test` | Tek bir katmanı doğrudan test eder. |
| `GET` | `/admin/keys` | API anahtarlarını listeler (ad, ön ek, kapsamlar, durum). |
| `POST` | `/admin/keys` | Yeni API anahtarı oluşturur (`name`, `scopes`, `expires_days`). |
| `DELETE` | `/admin/keys/{name}` | Aktif bir API anahtarını iptal eder. |
| `GET` | `/admin/audit?hours=24&limit=100` | Son gateway/admin denetim kayıtlarını sorgular. |
| `GET` | `/admin/backups` | Yedekleme zamanlaması ve SQLite yedek dosyalarının listesi. |
| `POST` | `/admin/backups` | Anında çevrimiçi SQLite yedeği alır (WAL uyumlu, gzip sıkıştırmalı, bütünlük doğrulamalı). |
| `GET` | `/admin/jobs` | Zamanlanmış Hermes işlerini sonraki çalışma zamanı ve son durumla listeler. |
| `POST` | `/admin/jobs` | Tekrarlayan (`cron`/`interval`) veya manuel çok adımlı iş (`llm`, `http_get`, `health`, `gh_safe`) oluşturur. |
| `PATCH` | `/admin/jobs/{job_id}` | İşin zamanlamasını, adımlarını, etkin durumunu, zaman aşımını, yeniden deneme veya Telegram bildirimini günceller. |
| `DELETE` | `/admin/jobs/{job_id}` | Bir işi ve çalıştırma geçmişini siler. |
| `POST` | `/admin/jobs/{job_id}/run` | Bir işi anında manuel olarak çalıştırır ve çalıştırma kaydını döner. |
| `GET` | `/admin/jobs/runs` | Son iş çalıştırma geçmişini listeler (`?job_id=...&status=waiting_input&limit=50`). |
| `POST` | `/admin/jobs/runs/{run_id}/resume` | `waiting_input` durumundaki bir işi onay/yanıt ile kaldığı adımdan devam ettirir (atomik kilit; zaten çözüldüyse 409). |
| `POST` | `/admin/jobs/runs/{run_id}/cancel` | Duraklatılmış `waiting_input` iş çalıştırmasını reddedip iptal eder. |
