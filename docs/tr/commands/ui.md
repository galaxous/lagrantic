# Web ve Masaüstü Arayüzü

Lagrantic, Rust (`axum` + gömülü Nuxt 3 / Naive UI) tabanlı hafif bir web sunucusu (`lagrantic-ui`) ve masaüstü uygulaması (`lagrantic-desktop`) içerir.

## Yerel Çalıştırma

```bash
# Web arayüzü (varsayılan: http://127.0.0.1:4178)
lagrantic-ui

# Masaüstü penceresi
lagrantic-desktop
```

Sunucu; `LAGRANTIC_GATEWAY_URL` / `MAGENT_URL` (ortam değişkeni, `.env` veya `config.yaml`) ve `LAGRANTIC_API_KEY` / `MAGENT_API_KEY` (veya macOS Keychain `gateway-api-key`) değerlerini sunucu tarafında okur; anahtar tarayıcıya gönderilmez.

## Kimlik Doğrulama (Merkezi Sunucu Modu)

`LAGRANTIC_UI_PASSWORD` (veya `LAGRANTIC_UI_TOKEN`) tanımlandığında panel açılışta giriş ekranı gösterir ve oturumu `HttpOnly` cookie (`lagrantic_session`) ile tutar.

## Subdomain Kurulumu (`lagrant ui-domain`)

`lagrantic-ui` servisini port yazmadan `nginx` arkasında yayınlamak için:

```bash
# Yalnızca Tailscale içi (Tailscale IP'niz zorunludur)
sudo lagrant ui-domain lagrantic.example.com --tailscale-ip <TAILSCALE_IP>

# Genel internet + Let's Encrypt HTTPS
sudo lagrant ui-domain lagrantic.example.com --public --https
```

| Bayrak | Varsayılan | Açıklama |
| :--- | :--- | :--- |
| `--tailscale-ip` | — | Dinlenecek Tailscale IP'si (`--public` verilmediğinde zorunlu) |
| `--port` | `4178` | `lagrantic-ui` portu |
| `--public` | `false` | Tüm arayüzlerde (`80`) dinle |
| `--https` | `false` | Kurulum sonrası `certbot --nginx` çalıştır |

### Cloudflare DNS-only ve Tailscale MagicDNS

`lagrantic-ui` servisini yalnızca Tailscale ağı üzerinden yayınlarken:

- **Cloudflare DNS (DNS only / gri bulut):** Subdomain'iniz için (ör. `lagrantic.example.com`) sunucunun `<TAILSCALE_IP>` adresine işaret eden bir `A` kaydı oluşturun ve proxy durumunu **DNS only (gri bulut)** yapın. Turuncu bulutu (Proxied) açmayın; Cloudflare özel `100.64.0.0/10` Tailscale adreslerine erişemez.
- **Tailscale IP öğrenme:** `--tailscale-ip` bayrağı ve DNS `A` kaydı için sunucuda `tailscale ip -4` komutunu çalıştırın.
- **Tailscale MagicDNS:** Aynı tailnet'e bağlı cihazlar sunucuya doğrudan MagicDNS adıyla (`http://<makine-adi>.<tailnet>.ts.net:4178`) veya DNS-only kaydı ile `nginx` yapılandırması tamamlandıktan sonra özel subdomain üzerinden erişebilir.
- **HTTPS notu:** `certbot --nginx` (`--https`), `80` portu üzerinden HTTP-01 doğrulaması yapar ve `--public` gerektirir. Yalnızca Tailscale kurulumlarında trafik zaten şifreli WireGuard tüneli üzerinden aktığından HTTP kullanabilirsiniz (veya DNS-01 / `tailscale cert` yöntemini ayrıca yapılandırabilirsiniz).

## Arayüz Sayfaları

- **Dashboard (`/`):** Gateway sağlığı, hazır model sayısı, günlük bütçe ilerlemesi, memory istatistikleri ve model zinciri durumu.
- **Modeller (`/models`):** Tier açma/kapama, yönlendirme sırasını değiştirme, canlı düzenleme (`PATCH /admin/models/{name}`), canlı test, çalışma zamanı modeli ekleme/silme veya sıfırlama.
- **Kullanım (`/usage`):** Model, anahtar, iş veya gün kırılımlı etkileşimli trend/dağılım grafiği (istek, token, maliyet), tablo dökümü ve günlük bütçe ayarları.
- **Memory (`/memory`):** Bağlam isabet istatistikleri, memory arama (`POST /v1/memory/context`), manuel `decision`/`fact`/`note` kaydı ekleme (`POST /v1/memory/events`), rol filtreli oturum görüntüleyici ve tekil düğüm veya tam oturum silme (`POST /v1/memory/forget`).
- **Anahtarlar (`/keys`):** API anahtarı listeleme, oluşturma (kapsam ve süre ile), iptal etme ve anahtar bazlı günlük USD bütçesi belirleme.
- **Sohbet (`/chat`):** Model seçerek gateway üzerinden canlı SSE akışlı test konsolu (`POST /v1/chat/completions`), Markdown ve kopyalanabilir kod blokları, akışı durdurma, tarayıcı (`localStorage`) sohbet geçmişi, isteğe bağlı **DB'de sakla** anahtarı ve `telegram:*`, `job:*` veya `project:*` gateway oturumlarına bağlanıp devam etme seçicisi.
- **Hermes İşler (`/jobs`):** Tekrarlayan (`cron`/`interval`) veya manuel çok adımlı işler (`llm`, `health`, `http_get`, `gh_safe`, `wait_input` ve `{{prev}}` aktarımı), anında çalıştırma, `waiting_input` onay/yanıt kapılarını Web UI veya Telegram'dan (`/pending`, `/approve`, `/reply`, `/reject`, 24 saat süre aşımı) çift yönlü çözme, adım günlükleri ve Markdown çıktıları, ve `job:<ad>` oturumuyla doğrudan `/chat` üzerinden interaktif devam etme.
- **Denetim (`/audit`):** Gateway ve admin isteklerinin filtrelenebilir zaman çizelgesi (`GET /admin/audit`).
- **Yedekler (`/backups`):** SQLite yedekleme zamanlaması, mevcut yedek dosyaları (`GET /admin/backups`) ve tek tıkla manuel yedek alma (`POST /admin/backups`).
- **Ayarlar (`/settings`):** Gateway node bilgileri, koyu/açık tema geçişi, **EN / TR** dil seçici (üst çubukta da mevcut) ve kimlik doğrulama durumu.
