<script setup lang="ts">
import { h, computed, onMounted } from 'vue'
import {
  NCard, NDataTable, NTag, NSwitch, NButton, NBadge, NSpace, NModal, NForm, NFormItem, NInput, NInputNumber, NSelect, useMessage,
  type DataTableColumns,
} from 'naive-ui'
import type { ModelRow } from '~/types/api'
import { useModels } from '~/composables/useModels'
import { useGateway } from '~/composables/useGateway'

const msg = useMessage()
const { search } = useGateway()
const { models, loading, error, load, toggle, patch, move, test, add, remove, resetOrder } = useModels()

const showAdd = ref(false)
const showEdit = ref(false)
const editTarget = ref<string>('')
const savingEdit = ref(false)
const testResult = ref<{ name: string; data: unknown } | null>(null)
const form = reactive({ name: '', tier: 'custom', runtime: '', model: '', api_base: '' })
const editForm = reactive<{
  model: string
  timeout: number | null
  price_in: number | null
  price_out: number | null
  max_concurrency: number | null
  queue_wait: number | null
}>({
  model: '',
  timeout: null,
  price_in: null,
  price_out: null,
  max_concurrency: null,
  queue_wait: null,
})

onMounted(load)

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  if (!q) return models.value
  return models.value.filter((m) => [m.name, m.tier, m.runtime, m.model].join(' ').toLowerCase().includes(q))
})

function openEdit(r: ModelRow) {
  editTarget.value = r.name
  editForm.model = r.model
  editForm.timeout = r.timeout ?? null
  editForm.price_in = r.price_in ?? null
  editForm.price_out = r.price_out ?? null
  editForm.max_concurrency = r.max_concurrency ?? null
  editForm.queue_wait = r.queue_wait ?? null
  showEdit.value = true
}

async function onSaveEdit() {
  savingEdit.value = true
  try {
    const body: Record<string, unknown> = {}
    if (editForm.model.trim()) body.model = editForm.model.trim()
    if (editForm.timeout != null && editForm.timeout > 0) body.timeout = editForm.timeout
    if (editForm.price_in != null && editForm.price_in >= 0) body.price_in = editForm.price_in
    if (editForm.price_out != null && editForm.price_out >= 0) body.price_out = editForm.price_out
    if (editForm.max_concurrency != null && editForm.max_concurrency >= 0) body.max_concurrency = editForm.max_concurrency
    if (editForm.queue_wait != null && editForm.queue_wait >= 0) body.queue_wait = editForm.queue_wait
    await patch(editTarget.value, body)
    showEdit.value = false
    msg.success(`${editTarget.value} güncellendi`)
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  } finally {
    savingEdit.value = false
  }
}

async function onTest(name: string) {
  try {
    testResult.value = { name, data: await test(name) }
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  }
}

async function onAdd() {
  try {
    await add({
      name: form.name.trim(),
      tier: form.tier,
      runtime: form.runtime.trim(),
      model: form.model.trim(),
      ...(form.api_base.trim() ? { api_base: form.api_base.trim() } : {}),
    })
    showAdd.value = false
    Object.assign(form, { name: '', tier: 'custom', runtime: '', model: '', api_base: '' })
    msg.success('Model eklendi')
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  }
}

const columns: DataTableColumns<ModelRow> = [
  { title: '#', key: 'position', width: 52, render: (r) => (r.position != null ? r.position + 1 : '—') },
  {
    title: 'Ad',
    key: 'name',
    render: (r) =>
      h(NSpace, { align: 'center', size: 6 }, () => [
        h('b', r.name),
        r.source === 'runtime' ? h(NTag, { size: 'tiny', type: 'info' }, () => 'runtime') : null,
        r.overridden ? h(NTag, { size: 'tiny', type: 'warning', bordered: false }, () => 'override') : null,
      ]),
  },
  {
    title: 'Tier',
    key: 'tier',
    render: (r) => h(NTag, { size: 'small', bordered: false, type: r.tier === 'paid' ? 'warning' : r.tier === 'free' ? 'success' : 'info' }, () => r.tier),
  },
  { title: 'Runtime / Model', key: 'model', render: (r) => h('div', [h('div', r.runtime), h('code', { style: 'opacity:0.65;font-size:12px' }, r.model)]) },
  {
    title: 'Durum',
    key: 'reason',
    render: (r) =>
      h(NSpace, { align: 'center', size: 6 }, () => [
        h(NBadge, { dot: true, type: r.available === true ? 'success' : r.available === false ? 'error' : 'default' }),
        h('span', r.reason ?? ''),
      ]),
  },
  {
    title: 'Etkin',
    key: 'enabled',
    render: (r) => h(NSwitch, { value: r.enabled, 'onUpdate:value': () => toggle(r.name, r.enabled).catch((e) => msg.error(e.message)) }),
  },
  {
    title: '',
    key: 'actions',
    align: 'right',
    render: (r, idx) =>
      h(NSpace, { justify: 'end', size: 6 }, () => [
        h(NButton, { size: 'tiny', disabled: idx === 0, onClick: () => move(r.name, -1) }, () => '↑'),
        h(NButton, { size: 'tiny', disabled: idx === filtered.value.length - 1, onClick: () => move(r.name, 1) }, () => '↓'),
        h(NButton, { size: 'tiny', onClick: () => openEdit(r) }, () => 'Düzenle'),
        h(NButton, { size: 'tiny', onClick: () => onTest(r.name) }, () => 'Test'),
        h(
          NButton,
          {
            size: 'tiny',
            type: 'error',
            quaternary: true,
            onClick: () => remove(r.name, r.source === 'runtime').then(() => msg.success('Tamam')).catch((e) => msg.error(e.message)),
          },
          () => (r.source === 'runtime' ? 'Sil' : 'Sıfırla'),
        ),
      ]),
  },
]
</script>

<template>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px">
    <div>
      <h1 style="margin: 0; font-size: 22px">Modeller</h1>
      <div style="opacity: 0.65">Yönlendirme zinciri — değişiklikler bir sonraki istekte geçerli olur</div>
    </div>
    <n-space>
      <n-button @click="resetOrder">Sırayı sıfırla</n-button>
      <n-button type="primary" @click="showAdd = true">Model ekle</n-button>
    </n-space>
  </div>

  <n-card content-style="padding: 0">
    <n-data-table :columns="columns" :data="filtered" :loading="loading" :bordered="false" />
  </n-card>
  <div v-if="error" style="color: #d1332a; margin-top: 12px">{{ error }}</div>

  <n-modal v-model:show="showAdd" preset="card" title="Model ekle" style="width: 440px">
    <n-form>
      <n-form-item label="Ad"><n-input v-model:value="form.name" placeholder="ör. my-model" /></n-form-item>
      <n-form-item label="Tier">
        <n-select v-model:value="form.tier" :options="['custom', 'free', 'local', 'paid'].map((v) => ({ label: v, value: v }))" />
      </n-form-item>
      <n-form-item label="Runtime"><n-input v-model:value="form.runtime" placeholder="openai, anthropic, gemini…" /></n-form-item>
      <n-form-item label="Model"><n-input v-model:value="form.model" placeholder="model kimliği" /></n-form-item>
      <n-form-item label="API base (opsiyonel)"><n-input v-model:value="form.api_base" /></n-form-item>
    </n-form>
    <template #footer>
      <n-space justify="end">
        <n-button @click="showAdd = false">Vazgeç</n-button>
        <n-button type="primary" @click="onAdd">Ekle</n-button>
      </n-space>
    </template>
  </n-modal>

  <n-modal v-model:show="showEdit" preset="card" :title="`Düzenle: ${editTarget}`" style="width: 460px">
    <n-form label-placement="top">
      <n-form-item label="Model kimliği">
        <n-input v-model:value="editForm.model" placeholder="model kimliği" />
      </n-form-item>
      <n-form-item label="Zaman aşımı (sn)">
        <n-input-number v-model:value="editForm.timeout" :min="1" :step="5" clearable style="width: 100%" placeholder="varsayılan" />
      </n-form-item>
      <n-form-item label="Girdi fiyatı ($ / 1M token)">
        <n-input-number v-model:value="editForm.price_in" :min="0" :step="0.1" clearable style="width: 100%" placeholder="varsayılan" />
      </n-form-item>
      <n-form-item label="Çıktı fiyatı ($ / 1M token)">
        <n-input-number v-model:value="editForm.price_out" :min="0" :step="0.1" clearable style="width: 100%" placeholder="varsayılan" />
      </n-form-item>
      <n-form-item label="Max eşzamanlılık (0 = limitsiz)">
        <n-input-number v-model:value="editForm.max_concurrency" :min="0" :step="1" clearable style="width: 100%" placeholder="varsayılan" />
      </n-form-item>
      <n-form-item label="Kuyruk bekleme (sn)">
        <n-input-number v-model:value="editForm.queue_wait" :min="0" :step="5" clearable style="width: 100%" placeholder="varsayılan" />
      </n-form-item>
    </n-form>
    <template #footer>
      <n-space justify="end">
        <n-button @click="showEdit = false">Vazgeç</n-button>
        <n-button type="primary" :loading="savingEdit" @click="onSaveEdit">Kaydet</n-button>
      </n-space>
    </template>
  </n-modal>

  <n-modal :show="!!testResult" preset="card" :title="`Test: ${testResult?.name}`" style="width: 480px" @update:show="testResult = null">
    <pre style="margin: 0; white-space: pre-wrap; font-size: 12px">{{ JSON.stringify(testResult?.data, null, 2) }}</pre>
  </n-modal>
</template>
