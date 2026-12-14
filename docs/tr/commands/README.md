# CLI Referansı (`lagrant`)

Ana komut `lagrant`'tır; geriye dönük uyumluluk için `magent` alias'ı da birebir aynı şekilde çalışır.

## Temel Komutlar

```bash
lagrant nodes                                  # Tailscale ve config peer'larını listele
lagrant health [--node <ad>]                   # Gateway sağlık ve katman durumu
lagrant ask "Bu hatayı açıkla" [--stream]       # Zincir üzerinden sor
lagrant usage [--by tier|key|job|day] [--days N]
lagrant budget [set --daily 1.0 --on-exceed downgrade | reset]
```

## Model Zinciri Yönetimi

```bash
lagrant models                                 # Katmanları, sıralamayı ve fiyatları listele
lagrant models add <ad> --runtime ollama --model qwen2.5:14b --api-base http://minipc:11434
lagrant models remove <ad>                     # Çalışma zamanında eklenen katmanı sil
lagrant models enable|disable <ad>
lagrant models test <ad>                       # Tek kısa istekle katmanı doğrula
```

## Yedekleme (`lagrant backup`)

```bash
lagrant backup create [--mirror yol|user@host:/dizin] [--keep 14]
lagrant backup list
lagrant backup verify [dosya]
lagrant backup restore <dosya> --yes
lagrant backup schedule --on-calendar daily --keep 14
```

### `lagrant ui-domain`

`lagrantic-ui` için bir domain veya subdomain üzerinde `nginx` reverse proxy yapılandırır:

```bash
sudo lagrant ui-domain lagrantic.example.com --tailscale-ip <TAILSCALE_IP>
```

Tüm bayraklar (`--public`, `--https`, `--port`) için [Web ve Masaüstü Arayüzü](/tr/commands/ui) sayfasına bakın.
