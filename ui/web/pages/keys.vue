<script setup lang="ts">
import { h, computed, onMounted } from 'vue'
import {
  NCard, NDataTable, NTag, NButton, NSpace, NModal, NForm, NFormItem, NInput, NSelect, NInputNumber, NAlert, useMessage,
  type DataTableColumns,
} from 'naive-ui'
import { useKeys, type ApiKeyRow } from '~/composables/useKeys'
import { useGateway } from '~/composables/useGateway'

const msg = useMessage()
const { search } = useGateway()
const { keys, loading, error, load, create, revoke, setBudget } = useKeys()

const showAdd = ref(false)
const budgetKey = ref<string | null>(null)
const budgetForm = reactive({ daily_usd: 1.0 as number | null, on_exceed: 'downgrade' })
const createdToken = ref<string | null>(null)
const form = reactive({
  name: '',
  scopes: ['models', 'memory:read', 'memory:write'],
  expires_days: null as number | null,
})

const scopeOptions = ['models', 'memory:read', 'memory:write', 'memory:delete', 'admin'].map((v) => ({ label: v, value: v }))

onMounted(load)

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return q ? keys.value.filter((k) => k.name.toLowerCase().includes(q)) : keys.value
})

async function onCreate() {
  try {
    createdToken.value = await create(form.name.trim(), form.scopes, form.expires_days ?? undefined)
    showAdd.value = false
    form.name = ''
    form.expires_days = null
    msg.success('Anahtar oluşturuldu')
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  }
}

const columns: DataTableColumns<ApiKeyRow> = [
  { title: 'Ad', key: 'name', render: (r) => h('b', r.name) },
  { title: 'Ön ek', key: 'prefix', render: (r) => h('code', r.prefix ?? '—') },
  {
    title: 'Kapsamlar',
    key: 'scopes',
    render: (r) => {
      const list = Array.isArray(r.scopes) ? r.scopes : String(r.scopes ?? '').split(',').filter(Boolean)
      return h(NSpace, { size: 4 }, () => list.map((s) => h(NTag, { size: 'small', bordered: false }, () => s)))
    },
  },
  {
    title: 'Durum',
    key: 'revoked_at',
    render: (r) => h(NTag, { size: 'small', type: r.revoked_at ? 'error' : 'success', bordered: false }, () => (r.revoked_at ? 'iptal' : 'aktif')),
  },
  {
    title: '',
    key: 'actions',
    align: 'right',
    render: (r) =>
      r.revoked_at
        ? null
        : h(NSpace, { justify: 'end', size: 6 }, () => [
            h(NButton, { size: 'tiny', onClick: () => { budgetKey.value = r.name } }, () => 'Bütçe'),
            h(NButton, { size: 'tiny', type: 'error', quaternary: true, onClick: () => revoke(r.name).then(() => msg.success('İptal edildi')) }, () => 'İptal et'),
          ]),
  },
]
</script>

<template>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px">
    <div>
      <h1 style="margin: 0; font-size: 22px">API Anahtarları</h1>
      <div style="opacity: 0.65">Gateway erişim anahtarlarını oluşturun ve yönetin</div>
    </div>
    <n-button type="primary" @click="showAdd = true">Anahtar oluştur</n-button>
  </div>

  <n-alert v-if="createdToken" type="success" title="Yeni API Anahtarı (yalnızca bir kez gösterilir)" closable style="margin-bottom: 16px" @close="createdToken = null">
    <code style="user-select: all">{{ createdToken }}</code>
  </n-alert>

  <n-card content-style="padding: 0">
    <n-data-table :columns="columns" :data="filtered" :loading="loading" :bordered="false" />
  </n-card>
  <div v-if="error" style="color: #d1332a; margin-top: 12px">{{ error }}</div>

  <n-modal v-model:show="showAdd" preset="card" title="Yeni API Anahtarı" style="width: 440px">
    <n-form>
      <n-form-item label="Ad"><n-input v-model:value="form.name" placeholder="ör. macbook-pro" /></n-form-item>
      <n-form-item label="Kapsamlar"><n-select v-model:value="form.scopes" multiple :options="scopeOptions" /></n-form-item>
      <n-form-item label="Geçerlilik (gün, opsiyonel)"><n-input-number v-model:value="form.expires_days" :min="1" style="width: 100%" /></n-form-item>
    </n-form>
    <template #footer>
      <n-space justify="end">
        <n-button @click="showAdd = false">Vazgeç</n-button>
        <n-button type="primary" @click="onCreate">Oluştur</n-button>
      </n-space>
    </template>
  </n-modal>

  <n-modal :show="!!budgetKey" preset="card" :title="`Bütçe: ${budgetKey}`" style="width: 400px" @update:show="budgetKey = null">
    <n-form>
      <n-form-item label="Günlük limit (USD)"><n-input-number v-model:value="budgetForm.daily_usd" :min="0.01" :step="0.5" style="width: 100%" /></n-form-item>
      <n-form-item label="Aşılınca">
        <n-select v-model:value="budgetForm.on_exceed" :options="[{ label: 'Ucuz modele düş', value: 'downgrade' }, { label: 'Engelle', value: 'block' }]" />
      </n-form-item>
    </n-form>
    <template #footer>
      <n-space justify="space-between">
        <n-button quaternary type="warning" @click="budgetKey && setBudget(budgetKey, { clear: true }).then(() => { budgetKey = null; msg.success('Bütçe sıfırlandı') })">Varsayılana dön</n-button>
        <n-space>
          <n-button @click="budgetKey = null">Vazgeç</n-button>
          <n-button type="primary" @click="budgetKey && setBudget(budgetKey, { daily_usd: budgetForm.daily_usd, on_exceed: budgetForm.on_exceed }).then(() => { budgetKey = null; msg.success('Bütçe kaydedildi') })">Kaydet</n-button>
        </n-space>
      </n-space>
    </template>
  </n-modal>
</template>
