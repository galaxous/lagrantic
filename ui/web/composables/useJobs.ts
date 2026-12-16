import { apiFetch } from './useApi'

export interface JobStep {
  type: 'llm' | 'http_get' | 'health' | 'gh_safe' | 'wait_input'
  prompt?: string
  model?: string
  system?: string
  url?: string
  timeout?: number
  args?: string[]
}

export interface JobRow {
  id: string
  name: string
  description: string
  schedule_kind: 'manual' | 'interval' | 'cron'
  schedule_value: string
  steps: JobStep[]
  session_id: string
  model?: string | null
  timeout_seconds: number
  max_retries: number
  notify_telegram: number
  enabled: boolean
  next_run_at?: number | null
  last_run_at?: number | null
  last_status?: string | null
  last_duration_ms?: number | null
  last_error?: string | null
}

export interface JobRunRow {
  id: string
  job_id: string
  job_name: string
  trigger: string
  status: string
  started_at: number
  finished_at?: number | null
  duration_ms?: number | null
  model?: string | null
  output: string
  error?: string | null
  current_step?: number
  wait_prompt?: string | null
  expires_at?: number | null
  steps_log: Array<{
    step: number
    type: string
    status: string
    attempts: number
    duration_ms: number
    output?: string
    error?: string
  }>
}

export function useJobs() {
  const jobs = ref<JobRow[]>([])
  const runs = ref<JobRunRow[]>([])
  const loading = ref(false)
  const runningId = ref<string | null>(null)
  const resumingId = ref<string | null>(null)
  const error = ref<string | null>(null)

  const pendingRuns = computed(() => runs.value.filter((r) => r.status === 'waiting_input'))

  async function load() {
    loading.value = true
    error.value = null
    try {
      const [jRes, rRes] = await Promise.all([
        apiFetch<{ data: JobRow[] }>('admin/jobs'),
        apiFetch<{ data: JobRunRow[] }>('admin/jobs/runs?limit=50'),
      ])
      jobs.value = jRes.data ?? []
      runs.value = rRes.data ?? []
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      loading.value = false
    }
  }

  async function create(payload: Record<string, unknown>) {
    await apiFetch('admin/jobs', { method: 'POST', body: payload })
    await load()
  }

  async function update(id: string, payload: Record<string, unknown>) {
    await apiFetch(`admin/jobs/${encodeURIComponent(id)}`, { method: 'PATCH', body: payload })
    await load()
  }

  async function remove(id: string) {
    await apiFetch(`admin/jobs/${encodeURIComponent(id)}`, { method: 'DELETE' })
    await load()
  }

  async function runNow(id: string): Promise<JobRunRow> {
    runningId.value = id
    try {
      const res = await apiFetch<JobRunRow>(`admin/jobs/${encodeURIComponent(id)}/run`, { method: 'POST' })
      await load()
      return res
    } finally {
      runningId.value = null
    }
  }

  async function resumeRun(runId: string, opts: { approve: boolean; reply?: string }): Promise<JobRunRow> {
    resumingId.value = runId
    try {
      const res = await apiFetch<JobRunRow>(`admin/jobs/runs/${encodeURIComponent(runId)}/resume`, {
        method: 'POST',
        body: { approve: opts.approve, reply: opts.reply ?? '', actor: 'ui' },
      })
      await load()
      return res
    } finally {
      resumingId.value = null
    }
  }

  return { jobs, runs, pendingRuns, loading, runningId, resumingId, error, load, create, update, remove, runNow, resumeRun }
}
