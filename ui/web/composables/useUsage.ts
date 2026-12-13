import type { BudgetReport, UsageRow } from '~/types/api'
import { apiFetch } from './useApi'

export function useUsage() {
  const rows = ref<UsageRow[]>([])
  const budget = ref<BudgetReport | null>(null)
  const by = ref<'tier' | 'key' | 'job' | 'day'>('tier')
  const days = ref<1 | 7 | 30>(7)
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function load() {
    loading.value = true
    error.value = null
    try {
      const [u, b] = await Promise.all([
        apiFetch<{ data: UsageRow[] }>(`admin/usage?by=${by.value}&days=${days.value}`),
        apiFetch<BudgetReport>('admin/budget').catch(() => null),
      ])
      rows.value = u.data ?? []
      budget.value = b
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      loading.value = false
    }
  }

  async function saveBudget(daily_usd: number, on_exceed: string) {
    await apiFetch('admin/budget', { method: 'PUT', body: { daily_usd, on_exceed } })
    await load()
  }

  return { rows, budget, by, days, loading, error, load, saveBudget }
}
