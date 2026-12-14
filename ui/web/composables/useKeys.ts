import { apiFetch } from './useApi'

export interface ApiKeyRow {
  name: string
  prefix?: string
  scopes?: string[] | string
  created_at?: number
  expires_at?: number | null
  revoked_at?: number | null
}

export function useKeys() {
  const keys = ref<ApiKeyRow[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function load() {
    loading.value = true
    error.value = null
    try {
      const res = await apiFetch<{ data: ApiKeyRow[] }>('admin/keys')
      keys.value = res.data ?? []
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      loading.value = false
    }
  }

  async function create(name: string, scopes: string[], expires_days?: number) {
    const res = await apiFetch<{ name: string; token: string }>('admin/keys', {
      method: 'POST',
      body: { name, scopes, ...(expires_days ? { expires_days } : {}) },
    })
    await load()
    return res.token
  }

  async function revoke(name: string) {
    await apiFetch(`admin/keys/${encodeURIComponent(name)}`, { method: 'DELETE' })
    await load()
  }

  async function setBudget(name: string, opts: { daily_usd?: number | null; on_exceed?: string; clear?: boolean }) {
    await apiFetch(`admin/keys/${encodeURIComponent(name)}/budget`, {
      method: 'PUT',
      body: opts,
    })
    await load()
  }

  return { keys, loading, error, load, create, revoke, setBudget }
}
