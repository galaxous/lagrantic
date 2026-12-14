import { apiFetch } from './useApi'

export interface BackupRow {
  name?: string
  path?: string
  size_bytes?: number
  modified?: string
  mtime?: number
}

export interface BackupCreateResult {
  path: string
  size_bytes: number
  sha256: string
  compressed: boolean
  integrity: string
  pruned: number
}

export function useBackups() {
  const rows = ref<BackupRow[]>([])
  const schedule = ref<Record<string, unknown> | null>(null)
  const loading = ref(false)
  const creating = ref(false)
  const error = ref<string | null>(null)

  async function load() {
    loading.value = true
    error.value = null
    try {
      const res = await apiFetch<{ schedule?: Record<string, unknown>; data?: BackupRow[] }>('admin/backups')
      schedule.value = res.schedule ?? null
      rows.value = res.data ?? []
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      loading.value = false
    }
  }

  async function create(): Promise<BackupCreateResult> {
    creating.value = true
    error.value = null
    try {
      const res = await apiFetch<BackupCreateResult>('admin/backups', { method: 'POST' })
      await load()
      return res
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : String(e)
      throw e
    } finally {
      creating.value = false
    }
  }

  return { rows, schedule, loading, creating, error, load, create }
}
