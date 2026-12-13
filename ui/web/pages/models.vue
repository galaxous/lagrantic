<script setup lang="ts">
import { h, computed, onMounted } from 'vue'
import {
  NCard, NDataTable, NTag, NSwitch, NButton, NBadge, NSpace, NModal, NForm, NFormItem, NInput, NSelect, useMessage,
  type DataTableColumns,
} from 'naive-ui'
import type { ModelRow } from '~/types/api'
import { useModels } from '~/composables/useModels'
import { useGateway } from '~/composables/useGateway'

const msg = useMessage()
const { search } = useGateway()
const { models, loading, error, load, toggle, move, test, add, remove, resetOrder } = useModels()

const showAdd = ref(false)
const testResult = ref<{ name: string; data: unknown } | null>(null)
const form = reactive({ name: '', tier: 'custom', runtime: '', model: '', api_base: '' })

onMounted(load)

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  if (!q) return models.value
  return models.value.filter((m) => [m.name, m.tier, m.runtime, m.model].join(' ').toLowerCase().includes(q))
})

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
        h(NButton, { size: 'tiny', onClick: () => onTest(r.name) }, () => 'Test'),
        h(NButton, { size: 'tiny', type: 'error', quaternary: true, onClick: () => remove(r.name).then(() => msg.success('Tamam')) }, () => r.source === 'runtime' ? 'Sil' : 'Sıfırla'),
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

  <n-modal :show="!!testResult" preset="card" :title="`Test: ${testResult?.name}`" style="width: 480px" @update:show="testResult = null">
    <pre style="margin: 0; white-space: pre-wrap; font-size: 12px">{{ JSON.stringify(testResult?.data, null, 2) }}</pre>
  </n-modal>
</template>
