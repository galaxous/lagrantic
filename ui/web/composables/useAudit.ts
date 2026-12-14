import { apiFetch } from './useApi'

export interface AuditRow {
  ts: number
  key: string
  method: string
  path: string
  status: number
  client?: string | null
  tool?: string | null
}

export function useAudit() {
  const rows = ref<AuditRow[]>([])
  const hours = ref<number>(24)
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function load() {
    loading.value = true
    error.value = null
    try {
      const res = await apiFetch<{ data: AuditRow[] }>(`admin/audit?hours=${hours.value}&limit=200`)
      rows.value = res.data ?? []
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      loading.value = false
    }
  }

  return { rows, hours, loading, error, load }
}
