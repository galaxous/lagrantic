# Senaryo 2: Birden Fazla İstemci Cihazını Bağlama

Birden fazla geliştirme makinesini (macOS / Linux / Windows) merkezi gateway'e `client` olarak bağlayıp tüm IDE/agent araçlarında ortak hafıza kullanma adımları.

## 1. Gateway Üzerinde İstemci Anahtarı Üretme

```bash
# Tam yetkili (admin dahil) istemci anahtarı:
lagrant key create workstation-1 --scopes memory:read,memory:write,models,admin

# Yalnızca hafıza ve model erişimi olan istemci anahtarı:
lagrant key create workstation-2 --scopes memory:read,memory:write,models
```

## 2. İstemci Makinede Bağlantı

```bash
lagrant client-setup --url http://<gateway-tailscale-ip>:8000
```

## 3. IDE ve Agent Entegrasyonları

```bash
lagrant integrate all --url http://<gateway-tailscale-ip>:8000
cd /proje/dizini && lagrant rules install
```

## 4. Doğrulama

```bash
lagrant nodes
lagrant budget
lagrant models
```
