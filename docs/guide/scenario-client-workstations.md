# Scenario 2: Connecting Multiple Client Workstations

Connect multiple development machines (macOS / Linux / Windows) as `client` nodes to the central gateway and share memory across all IDE/agent tools.

## 1. Create Scoped Client Keys on the Gateway

```bash
# Full-access client key (including admin):
lagrant key create workstation-1 --scopes memory:read,memory:write,models,admin

# Standard client key (memory + models only):
lagrant key create workstation-2 --scopes memory:read,memory:write,models
```

## 2. Connect the Client Machine

```bash
lagrant client-setup --url http://<gateway-tailscale-ip>:8000
```

## 3. Install IDE & Agent Integrations

```bash
lagrant integrate all --url http://<gateway-tailscale-ip>:8000
cd /path/to/project && lagrant rules install
```

## 4. Verify

```bash
lagrant nodes
lagrant budget
lagrant models
```
