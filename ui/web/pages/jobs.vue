<script setup lang="ts">
import { h, computed, onMounted } from 'vue'
import {
  NCard, NDataTable, NTag, NSwitch, NButton, NSpace, NModal, NForm, NFormItem, NInput,
  NInputNumber, NSelect, NDrawer, NDrawerContent, NPopconfirm, NAlert, useMessage,
  type DataTableColumns,
} from 'naive-ui'
import { useJobs, type JobRow, type JobRunRow } from '~/composables/useJobs'
import { useGateway } from '~/composables/useGateway'
import { useI18n } from '~/composables/useI18n'
import { renderMarkdown } from '~/utils/markdown'

const router = useRouter()
const msg = useMessage()
const { t, dateLocale } = useI18n()
const { health, search } = useGateway()
const { jobs, runs, pendingRuns, loading, runningId, resumingId, error, load, create, update, remove, runNow, resumeRun } = useJobs()

interface EditableStep {
  type: 'llm' | 'http_get' | 'health' | 'gh_safe' | 'wait_input'
  prompt: string
  url: string
  argsText: string
}

const showModal = ref(false)
const editingId = ref<string | null>(null)
const saving = ref(false)
const activeRun = ref<JobRunRow | null>(null)
const replyTexts = reactive<Record<string, string>>({})

const form = reactive({
  name: '',
  description: '',
  schedule_kind: 'cron' as 'manual' | 'interval' | 'cron',
  schedule_value: '30 8 * * *',
  model: '' as string,
  timeout_seconds: 120,
  max_retries: 1,
  notify_telegram: 0,
  enabled: true,
  steps: [{ type: 'llm', prompt: '', url: '', argsText: '' }] as EditableStep[],
})

onMounted(load)

const filteredJobs = computed(() => {
  const q = search.value.trim().toLowerCase()
  return q ? jobs.value.filter((j) => [j.name, j.description, j.schedule_value].join(' ').toLowerCase().includes(q)) : jobs.value
})

const modelOptions = computed(() => [
  { label: t('chat_auto_model'), value: '' },
  ...(health.value?.chain ?? []).map((c) => ({ label: `${c.name} (${c.model})`, value: c.name })),
])

const statusType = (s?: string | null): 'success' | 'error' | 'warning' | 'info' | 'default' => {
  if (s === 'completed' || s === 'ok') return 'success'
  if (s === 'failed' || s === 'error' || s === 'cancelled' || s === 'expired') return 'error'
  if (s === 'running') return 'info'
  if (s === 'skipped' || s === 'waiting_input') return 'warning'
  return 'default'
}

function openCreate() {
  editingId.value = null
  Object.assign(form, {
    name: '',
    description: '',
    schedule_kind: 'cron',
    schedule_value: '30 8 * * *',
    model: '',
    timeout_seconds: 120,
    max_retries: 1,
    notify_telegram: 0,
    enabled: true,
    steps: [{ type: 'health', prompt: '', url: '', argsText: '' }, { type: 'llm', prompt: 'Summarize this gateway health snapshot:\n{{prev}}', url: '', argsText: '' }],
  })
  showModal.value = true
}

function openEdit(r: JobRow) {
  editingId.value = r.id
  Object.assign(form, {
    name: r.name,
    description: r.description,
    schedule_kind: r.schedule_kind,
    schedule_value: r.schedule_value,
    model: r.model ?? '',
    timeout_seconds: r.timeout_seconds,
    max_retries: r.max_retries,
    notify_telegram: r.notify_telegram,
    enabled: r.enabled,
    steps: r.steps.map((s) => ({
      type: s.type,
      prompt: s.prompt ?? '',
      url: s.url ?? '',
      argsText: (s.args ?? []).join(' '),
    })),
  })
  showModal.value = true
}

function addStep() {
  if (form.steps.length < 5) {
    form.steps.push({ type: 'llm', prompt: '{{prev}}', url: '', argsText: '' })
  }
}

function removeStep(idx: number) {
  if (form.steps.length > 1) form.steps.splice(idx, 1)
}

async function onSave() {
  saving.value = true
  try {
    const steps = form.steps.map((s) => {
      if (s.type === 'llm') return { type: 'llm', prompt: s.prompt }
      if (s.type === 'wait_input') return { type: 'wait_input', prompt: s.prompt || 'Awaiting approval or input to continue.' }
      if (s.type === 'http_get') return { type: 'http_get', url: s.url }
      if (s.type === 'gh_safe') return { type: 'gh_safe', args: s.argsText.trim().split(/\s+/).filter(Boolean) }
      return { type: 'health' }
    })
    const payload = {
      name: form.name.trim(),
      description: form.description.trim(),
      schedule_kind: form.schedule_kind,
      schedule_value: form.schedule_kind === 'manual' ? '' : form.schedule_value.trim(),
      model: form.model || null,
      timeout_seconds: form.timeout_seconds,
      max_retries: form.max_retries,
      notify_telegram: form.notify_telegram,
      enabled: form.enabled,
      steps,
    }
    if (editingId.value) await update(editingId.value, payload)
    else await create(payload)
    showModal.value = false
    msg.success(t('jobs_saved'))
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  } finally {
    saving.value = false
  }
}

async function onRun(job: JobRow) {
  try {
    const res = await runNow(job.id)
    activeRun.value = res
    if (res.status === 'completed') msg.success(`${job.name}: ${t('jobs_run_ok')}`)
    else if (res.status === 'waiting_input') msg.warning(`${job.name}: ${t('jobs_waiting_msg')}`)
    else msg.error(`${job.name}: ${res.error || t('jobs_run_failed')}`)
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  }
}

async function onRespond(run: JobRunRow, approve: boolean) {
  try {
    const updated = await resumeRun(run.id, { approve, reply: replyTexts[run.id] ?? '' })
    replyTexts[run.id] = ''
    if (activeRun.value?.id === run.id) activeRun.value = updated
    if (!approve) msg.info(`${run.job_name}: ${t('jobs_rejected_ok')}`)
    else if (updated.status === 'waiting_input') msg.warning(`${run.job_name}: ${t('jobs_waiting_msg')}`)
    else if (updated.status === 'completed') msg.success(`${run.job_name}: ${t('jobs_resumed_ok')}`)
    else msg.error(`${run.job_name}: ${updated.error || t('jobs_run_failed')}`)
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  }
}

function openChat(sessionId: string) {
  router.push({ path: '/chat', query: { session: sessionId } })
}

const jobColumns = computed<DataTableColumns<JobRow>>(() => [
  {
    title: t('col_name'),
    key: 'name',
    render: (r) => h('div', [h('b', r.name), r.description ? h('div', { style: 'font-size:12px;opacity:0.65' }, r.description) : null]),
  },
  {
    title: t('jobs_schedule'),
    key: 'schedule_kind',
    render: (r) =>
      h('div', [
        h(NTag, { size: 'tiny', bordered: false }, () => (r.schedule_kind === 'manual' ? 'manual' : `${r.schedule_kind}: ${r.schedule_value}`)),
        r.next_run_at ? h('div', { style: 'font-size:11px;opacity:0.6;margin-top:2px' }, new Date(r.next_run_at * 1000).toLocaleString(dateLocale.value)) : null,
      ]),
  },
  {
    title: t('jobs_steps'),
    key: 'steps',
    render: (r) => h('code', { style: 'font-size:12px' }, r.steps.map((s) => s.type).join(' → ')),
  },
  {
    title: t('jobs_last_status'),
    key: 'last_status',
    render: (r) =>
      r.last_status
        ? h(NTag, { size: 'small', bordered: false, type: statusType(r.last_status) }, () => r.last_status!)
        : h('span', { style: 'opacity:0.45' }, '—'),
  },
  {
    title: t('models_enabled'),
    key: 'enabled',
    render: (r) =>
      h(NSwitch, {
        value: r.enabled,
        'onUpdate:value': (v: boolean) => update(r.id, { enabled: v }).catch((e) => msg.error(e.message)),
      }),
  },
  {
    title: '',
    key: 'actions',
    align: 'right',
    render: (r) =>
      h(NSpace, { justify: 'end', size: 6 }, () => [
        h(NButton, { size: 'tiny', type: 'primary', secondary: true, loading: runningId.value === r.id, onClick: () => onRun(r) }, () => t('jobs_run_now')),
        h(NButton, { size: 'tiny', onClick: () => openChat(r.session_id) }, () => t('jobs_chat')),
        h(NButton, { size: 'tiny', onClick: () => openEdit(r) }, () => t('edit')),
        h(
          NPopconfirm,
          { onPositiveClick: () => remove(r.id).then(() => msg.success(t('jobs_deleted'))).catch((e) => msg.error(e.message)) },
          {
            trigger: () => h(NButton, { size: 'tiny', type: 'error', quaternary: true }, () => t('delete')),
            default: () => t('jobs_confirm_delete'),
          },
        ),
      ]),
  },
])

const runColumns = computed<DataTableColumns<JobRunRow>>(() => [
  { title: t('jobs_started'), key: 'started_at', width: 165, render: (r) => new Date(r.started_at * 1000).toLocaleString(dateLocale.value) },
  { title: t('col_name'), key: 'job_name', render: (r) => h('b', r.job_name) },
  { title: t('jobs_trigger'), key: 'trigger', width: 110, render: (r) => h(NTag, { size: 'tiny', bordered: false }, () => r.trigger) },
  {
    title: t('col_status'),
    key: 'status',
    width: 115,
    render: (r) => h(NTag, { size: 'small', bordered: false, type: statusType(r.status) }, () => r.status),
  },
  { title: t('col_model'), key: 'model', render: (r) => r.model ?? '—' },
  {
    title: t('jobs_duration'),
    key: 'duration_ms',
    align: 'right',
    width: 90,
    render: (r) => (r.duration_ms != null ? `${(r.duration_ms / 1000).toFixed(1)}s` : '—'),
  },
])
</script>

<template>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px">
    <div>
      <h1 style="margin: 0; font-size: 22px">{{ t('jobs_title') }}</h1>
      <div style="opacity: 0.65">{{ t('jobs_sub') }}</div>
    </div>
    <n-space>
      <n-button size="small" @click="load">{{ t('refresh') }}</n-button>
      <n-button size="small" type="primary" @click="openCreate">{{ t('jobs_new') }}</n-button>
    </n-space>
  </div>

  <n-card v-if="pendingRuns.length" :title="t('jobs_pending_title')" size="small" style="margin-bottom: 20px; border-color: #f0a020">
    <n-card v-for="pr in pendingRuns" :key="pr.id" size="small" style="margin-bottom: 10px">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px">
        <n-space align="center" size="small">
          <b>{{ pr.job_name }}</b>
          <n-tag size="tiny" type="warning" :bordered="false">{{ pr.id }}</n-tag>
        </n-space>
        <n-button size="tiny" quaternary @click="activeRun = pr">{{ t('jobs_output') }}</n-button>
      </div>
      <div style="margin-bottom: 8px; font-size: 13px">{{ pr.wait_prompt }}</div>
      <div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap">
        <n-input
          v-model:value="replyTexts[pr.id]"
          size="small"
          style="flex: 1; min-width: 220px"
          :placeholder="t('jobs_reply_placeholder')"
          @keyup.enter="onRespond(pr, true)"
        />
        <n-button size="small" type="primary" :loading="resumingId === pr.id" @click="onRespond(pr, true)">
          {{ t('jobs_approve_resume') }}
        </n-button>
        <n-button size="small" type="error" secondary :loading="resumingId === pr.id" @click="onRespond(pr, false)">
          {{ t('jobs_reject') }}
        </n-button>
      </div>
    </n-card>
  </n-card>

  <n-card content-style="padding: 0" style="margin-bottom: 20px">
    <n-data-table :columns="jobColumns" :data="filteredJobs" :loading="loading" :bordered="false" />
  </n-card>

  <n-card :title="t('jobs_runs_title')" size="small" content-style="padding: 0">
    <n-data-table
      :columns="runColumns"
      :data="runs"
      :loading="loading"
      :bordered="false"
      :row-props="(r: JobRunRow) => ({ style: 'cursor:pointer', onClick: () => { activeRun = r } })"
    />
  </n-card>
  <div v-if="error" style="color: #d1332a; margin-top: 12px">{{ error }}</div>

  <n-modal v-model:show="showModal" preset="card" :title="editingId ? t('jobs_edit') : t('jobs_new')" style="width: 580px">
    <n-form label-placement="top" size="small">
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px">
        <n-form-item :label="t('col_name')"><n-input v-model:value="form.name" placeholder="morning-brief" /></n-form-item>
        <n-form-item :label="t('col_model')"><n-select v-model:value="form.model" :options="modelOptions" /></n-form-item>
      </div>
      <n-form-item :label="t('jobs_desc')"><n-input v-model:value="form.description" /></n-form-item>
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px">
        <n-form-item :label="t('jobs_schedule')">
          <n-select
            v-model:value="form.schedule_kind"
            :options="[
              { label: t('jobs_sched_cron'), value: 'cron' },
              { label: t('jobs_sched_interval'), value: 'interval' },
              { label: t('jobs_sched_manual'), value: 'manual' },
            ]"
          />
        </n-form-item>
        <n-form-item v-if="form.schedule_kind !== 'manual'" :label="t('jobs_sched_value')">
          <n-input v-model:value="form.schedule_value" :placeholder="form.schedule_kind === 'cron' ? '30 8 * * *' : '3600'" />
        </n-form-item>
      </div>
      <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px">
        <n-form-item :label="t('jobs_notify')">
          <n-select
            v-model:value="form.notify_telegram"
            :options="[
              { label: t('jobs_notify_off'), value: 0 },
              { label: t('jobs_notify_all'), value: 1 },
              { label: t('jobs_notify_err'), value: 2 },
            ]"
          />
        </n-form-item>
        <n-form-item :label="t('models_timeout')"><n-input-number v-model:value="form.timeout_seconds" :min="5" :max="600" style="width: 100%" /></n-form-item>
        <n-form-item :label="t('jobs_retries')"><n-input-number v-model:value="form.max_retries" :min="0" :max="5" style="width: 100%" /></n-form-item>
      </div>

      <div style="display: flex; justify-content: space-between; align-items: center; margin: 6px 0 8px">
        <span style="font-weight: 600; font-size: 13px">{{ t('jobs_steps') }} ({{ form.steps.length }}/5)</span>
        <n-button size="tiny" :disabled="form.steps.length >= 5" @click="addStep">+ {{ t('jobs_add_step') }}</n-button>
      </div>
      <div style="font-size: 11.5px; opacity: 0.65; margin-bottom: 8px">{{ t('jobs_prev_hint') }}</div>

      <n-card v-for="(s, idx) in form.steps" :key="idx" size="small" style="margin-bottom: 8px">
        <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px">
          <n-space align="center" size="small">
            <b>#{{ idx + 1 }}</b>
            <n-select
              v-model:value="s.type"
              size="tiny"
              style="width: 150px"
              :options="[
                { label: 'llm', value: 'llm' },
                { label: 'health', value: 'health' },
                { label: 'http_get', value: 'http_get' },
                { label: 'gh_safe (RO)', value: 'gh_safe' },
                { label: 'wait_input (gate)', value: 'wait_input' },
              ]"
            />
          </n-space>
          <n-button v-if="form.steps.length > 1" size="tiny" quaternary type="error" @click="removeStep(idx)">×</n-button>
        </div>
        <n-input v-if="s.type === 'llm'" v-model:value="s.prompt" type="textarea" :autosize="{ minRows: 2, maxRows: 5 }" placeholder="Prompt… ({{prev}})" />
        <n-input v-else-if="s.type === 'wait_input'" v-model:value="s.prompt" :placeholder="t('jobs_wait_prompt_placeholder')" />
        <n-input v-else-if="s.type === 'http_get'" v-model:value="s.url" placeholder="https://example.com/health" />
        <n-input v-else-if="s.type === 'gh_safe'" v-model:value="s.argsText" placeholder="pr list --repo galaxous/lagrantic --limit 5" />
      </n-card>
    </n-form>
    <template #footer>
      <n-space justify="end">
        <n-button @click="showModal = false">{{ t('cancel') }}</n-button>
        <n-button type="primary" :loading="saving" @click="onSave">{{ t('save') }}</n-button>
      </n-space>
    </template>
  </n-modal>

  <n-drawer :show="!!activeRun" :width="580" @update:show="activeRun = null">
    <n-drawer-content v-if="activeRun" :title="`${activeRun.job_name} · ${activeRun.status}`" closable>
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px">
        <n-space align="center" size="small">
          <n-tag size="small" :type="statusType(activeRun.status)" :bordered="false">{{ activeRun.status }}</n-tag>
          <span v-if="activeRun.model" style="font-size: 12px; opacity: 0.7">{{ activeRun.model }}</span>
          <span v-if="activeRun.duration_ms != null" style="font-size: 12px; opacity: 0.7">{{ (activeRun.duration_ms / 1000).toFixed(1) }}s</span>
        </n-space>
        <n-button size="small" type="primary" secondary @click="openChat(`job:${activeRun.job_name}`)">
          {{ t('jobs_continue_chat') }}
        </n-button>
      </div>

      <n-card v-if="activeRun.status === 'waiting_input'" size="small" style="margin-bottom: 14px; border-color: #f0a020">
        <div style="font-weight: 600; margin-bottom: 6px">{{ activeRun.wait_prompt }}</div>
        <n-input
          v-model:value="replyTexts[activeRun.id]"
          type="textarea"
          :autosize="{ minRows: 2, maxRows: 4 }"
          :placeholder="t('jobs_reply_placeholder')"
          style="margin-bottom: 10px"
        />
        <n-space>
          <n-button size="small" type="primary" :loading="resumingId === activeRun.id" @click="onRespond(activeRun, true)">
            {{ t('jobs_approve_resume') }}
          </n-button>
          <n-button size="small" type="error" secondary :loading="resumingId === activeRun.id" @click="onRespond(activeRun, false)">
            {{ t('jobs_reject') }}
          </n-button>
        </n-space>
      </n-card>

      <n-alert v-if="activeRun.error" type="error" style="margin-bottom: 12px">{{ activeRun.error }}</n-alert>

      <n-card v-if="activeRun.output" :title="t('jobs_output')" size="small" style="margin-bottom: 14px">
        <div class="md-body" v-html="renderMarkdown(activeRun.output)" />
      </n-card>

      <n-card v-if="activeRun.steps_log?.length" :title="t('jobs_steps_log')" size="small">
        <div v-for="st in activeRun.steps_log" :key="st.step" style="margin-bottom: 10px">
          <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px">
            <span><b>#{{ st.step }} {{ st.type }}</b> · {{ st.attempts }}x</span>
            <n-tag size="tiny" :type="statusType(st.status)" :bordered="false">{{ st.status }} ({{ st.duration_ms }}ms)</n-tag>
          </div>
          <pre v-if="st.error" style="margin: 0; color: #d1332a; white-space: pre-wrap; font-size: 11.5px">{{ st.error }}</pre>
          <pre v-else-if="st.output" style="margin: 0; opacity: 0.8; white-space: pre-wrap; font-size: 11.5px">{{ st.output }}</pre>
        </div>
      </n-card>
    </n-drawer-content>
  </n-drawer>
</template>
