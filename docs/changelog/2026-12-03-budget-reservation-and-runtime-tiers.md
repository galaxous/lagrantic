# 2026-12-03 · Tahmini bütçe rezervasyonu ve çalışma zamanında katman ekleme/silme · main'de (af69f35), v0.8.0

## Durum

`main'de` (af69f35). v0.8.0 olarak yayınlandı. Faz 1'in kalan son maddesi (madde 7: tahmini bütçe rezervasyonu) ile çalışma zamanında yeni katman ekleme/silme tamamlandı.

## Değişenler

- **Tahmini bütçe rezervasyonu** (`middle_agentic/server/budget.py`, `state.py`, `routes_chat.py`, `routes_admin.py`):
  - Ücretli bir istek sağlayıcıya gitmeden önce tahmini maliyet (`prompt_tokens` + `max_tokens`/`max_completion_tokens` veya varsayılan `512` çıkış token'ı) bellek içi `BudgetReservations` üzerinden rezerve edilir.
  - Eşzamanlı gelen istekler mevcut `spent_usd + reserved_usd` toplamına göre değerlendirilir; böylece paralel istekler günlük bütçeyi birlikte aşamaz.
  - Kalan bütçeyi tek başına aşan büyük istekler sağlayıcı çağrılmadan `downgrade` veya `block` (429) alır.
  - Rezervasyon, yanıt tamamlandığında, hata aldığında veya stream bittiğinde `finally` içinde serbest bırakılır.
  - `GET /admin/budget` (genel ve `?key=` sorgusu) artık canlı `reserved_usd` alanını da döner.
- **Çalışma zamanında katman ekleme/silme** (`middle_agentic/server/overrides.py`, `providers/chain.py`, `server/routes_admin.py`, `client/sdk.py`, `cli.py`):
  - `OverrideStore` içine `runtime_tiers` tablosu eklendi; `config.yaml` düzenlenmeden ve gateway yeniden başlatılmadan yeni katmanlar (uzak Ollama/vLLM node'ları dahil) eklenip silinebilir.
  - `POST /admin/models` yeni katman ekler (`source: "runtime"`, `api_base` dahil). Çakışan adlar `409`, ayrılmış adlar (`auto`, `local`, `profile:*` vb.) ve bilinmeyen runtime'lar `400` döner.
  - `DELETE /admin/models/{ad}?remove=true` yalnızca çalışma zamanında eklenen katmanları siler (sıra ve override kayıtlarını da temizler); `config.yaml` katmanlarında `400` döner (`disable` önerir).
  - SDK (`add_model`, `remove_model`) ve CLI (`magent models add ...`, `magent models remove <ad>`) eklendi.

## Doğrulama

- `./venv/bin/python -m pytest -q tests/test_budget_reservation.py tests/test_runtime_tiers.py tests/test_usage_budget.py tests/test_key_budget.py tests/test_live_control.py tests/test_chain_controls.py tests/test_client_admin.py`: 66 geçti.
- `./venv/bin/python -m pytest -q --ignore=tests/test_sdk.py --ignore=tests/test_mcp_http.py --ignore=tests/test_mcp_and_hook_script.py`: 236 geçti.

## Açık kalanlar

- Canlı gateway kurulumunda (RackNerd VPS) yeni model kimlik/fiyatlarının `magent models test` ile doğrulanması.
- Yeni ağ mimarisi yol haritası için `docs/ROADMAP.md` dosyasına bakın.
