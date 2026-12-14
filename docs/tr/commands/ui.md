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
