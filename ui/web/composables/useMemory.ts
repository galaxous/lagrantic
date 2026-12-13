import type { MemorySession, MemoryStatRow, SessionGraph } from '~/types/api'
import { apiFetch } from './useApi'

export function useMemory() {
  const stats = ref<MemoryStatRow[]>([])
  const sessions = ref<MemorySession[]>([])
  const days = ref<1 | 7 | 30>(7)
  const loading = ref(false)
  const error = ref<string | null>(null)

  const activeSession = ref<SessionGraph | null>(null)
  const drawerOpen = ref(false)
  const drawerLoading = ref(false)

  async function load() {
    loading.value = true
    error.value = null
    try {
      const [st, ses] = await Promise.all([
        apiFetch<{ data: MemoryStatRow[] }>(`admin/memory/stats?days=${days.value}`),
        apiFetch<{ sessions: MemorySession[] }>('v1/memory/sessions?limit=100'),
      ])
      stats.value = st.data ?? []
      sessions.value = ses.sessions ?? []
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      loading.value = false
    }
  }

  async function openSession(id: string) {
    drawerOpen.value = true
    drawerLoading.value = true
    activeSession.value = null
    try {
      activeSession.value = await apiFetch<SessionGraph>(`v1/memory/sessions/${encodeURIComponent(id)}?limit=200`)
    } finally {
      drawerLoading.value = false
    }
  }

  return { stats, sessions, days, loading, error, activeSession, drawerOpen, drawerLoading, load, openSession }
}
