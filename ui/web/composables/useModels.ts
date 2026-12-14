import type { ModelRow } from '~/types/api'
import { apiFetch } from './useApi'
import { useGateway } from './useGateway'

export function useModels() {
  const models = ref<ModelRow[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)
  const { refresh: refreshHealth } = useGateway()

  async function load() {
    loading.value = true
    error.value = null
    try {
      const res = await apiFetch<{ data: ModelRow[] }>('admin/models')
      models.value = res.data ?? []
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      loading.value = false
    }
  }

  async function toggle(name: string, enabled: boolean) {
    await apiFetch(`admin/models/${encodeURIComponent(name)}`, {
      method: 'PATCH',
      body: { enabled: !enabled },
    })
    await Promise.all([load(), refreshHealth()])
  }

  async function move(name: string, dir: -1 | 1) {
    const names = models.value.map((m) => m.name)
    const i = names.indexOf(name)
    const j = i + dir
    if (i < 0 || j < 0 || j >= names.length) return
    ;[names[i], names[j]] = [names[j], names[i]]
    await apiFetch('admin/models/order', { method: 'PUT', body: { names } })
    await Promise.all([load(), refreshHealth()])
  }

  async function test(name: string) {
    return apiFetch<Record<string, unknown>>(`admin/models/${encodeURIComponent(name)}/test`, {
      method: 'POST',
    })
  }

  async function add(payload: { name: string; tier: string; runtime: string; model: string; api_base?: string }) {
    await apiFetch('admin/models', { method: 'POST', body: payload })
    await Promise.all([load(), refreshHealth()])
  }

  async function patch(
    name: string,
    body: {
      model?: string
      timeout?: number
      price_in?: number
      price_out?: number
      max_concurrency?: number
      queue_wait?: number
    },
  ) {
    await apiFetch(`admin/models/${encodeURIComponent(name)}`, {
      method: 'PATCH',
      body,
    })
    await Promise.all([load(), refreshHealth()])
  }

  async function remove(name: string, isRuntime = false) {
    const q = isRuntime ? '?remove=true' : ''
    await apiFetch(`admin/models/${encodeURIComponent(name)}${q}`, { method: 'DELETE' })
    await Promise.all([load(), refreshHealth()])
  }

  async function resetOrder() {
    await apiFetch('admin/models/order', { method: 'DELETE' })
    await Promise.all([load(), refreshHealth()])
  }

  return { models, loading, error, load, toggle, patch, move, test, add, remove, resetOrder }
}
