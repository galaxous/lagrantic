<script setup lang="ts">
import { h, computed, onMounted } from 'vue'
import {
  NCard, NDataTable, NTag, NButton, NSpace, NModal, NForm, NFormItem, NInput, NSelect, NInputNumber, NAlert, useMessage,
  type DataTableColumns,
} from 'naive-ui'
import { useKeys, type ApiKeyRow } from '~/composables/useKeys'
import { useGateway } from '~/composables/useGateway'
import { useI18n } from '~/composables/useI18n'

const msg = useMessage()
const { t } = useI18n()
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
    msg.success(t('keys_created'))
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  }
}

const columns = computed<DataTableColumns<ApiKeyRow>>(() => [
  { title: t('col_name'), key: 'name', render: (r) => h('b', r.name) },
  { title: t('keys_prefix'), key: 'prefix', render: (r) => h('code', r.prefix ?? '—') },
  {
    title: t('keys_scopes'),
    key: 'scopes',
    render: (r) => {
      const list = Array.isArray(r.scopes) ? r.scopes : String(r.scopes ?? '').split(',').filter(Boolean)
      return h(NSpace, { size: 4 }, () => list.map((s) => h(NTag, { size: 'small', bordered: false }, () => s)))
    },
  },
  {
    title: t('col_status'),
    key: 'revoked_at',
    render: (r) => h(NTag, { size: 'small', type: r.revoked_at ? 'error' : 'success', bordered: false }, () => (r.revoked_at ? t('keys_revoked') : t('keys_active'))),
  },
  {
    title: '',
    key: 'actions',
    align: 'right',
    render: (r) =>
      r.revoked_at
        ? null
        : h(NSpace, { justify: 'end', size: 6 }, () => [
            h(NButton, { size: 'tiny', onClick: () => { budgetKey.value = r.name } }, () => t('keys_budget')),
            h(NButton, { size: 'tiny', type: 'error', quaternary: true, onClick: () => revoke(r.name).then(() => msg.success(t('keys_revoked_msg'))) }, () => t('keys_revoke')),
          ]),
  },
])
</script>

<template>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px">
    <div>
      <h1 style="margin: 0; font-size: 22px">{{ t('keys_title') }}</h1>
      <div style="opacity: 0.65">{{ t('keys_sub') }}</div>
    </div>
    <n-button type="primary" @click="showAdd = true">{{ t('keys_create') }}</n-button>
  </div>

  <n-alert v-if="createdToken" type="success" :title="t('keys_token_title')" closable style="margin-bottom: 16px" @close="createdToken = null">
    <code style="user-select: all">{{ createdToken }}</code>
  </n-alert>

  <n-card content-style="padding: 0">
    <n-data-table :columns="columns" :data="filtered" :loading="loading" :bordered="false" />
  </n-card>
  <div v-if="error" style="color: #d1332a; margin-top: 12px">{{ error }}</div>

  <n-modal v-model:show="showAdd" preset="card" :title="t('keys_create')" style="width: 440px">
    <n-form>
      <n-form-item :label="t('col_name')"><n-input v-model:value="form.name" placeholder="macbook-pro" /></n-form-item>
      <n-form-item :label="t('keys_scopes')"><n-select v-model:value="form.scopes" multiple :options="scopeOptions" /></n-form-item>
      <n-form-item :label="t('keys_expires')"><n-input-number v-model:value="form.expires_days" :min="1" style="width: 100%" /></n-form-item>
    </n-form>
    <template #footer>
      <n-space justify="end">
        <n-button @click="showAdd = false">{{ t('cancel') }}</n-button>
        <n-button type="primary" @click="onCreate">{{ t('create') }}</n-button>
      </n-space>
    </template>
  </n-modal>

  <n-modal :show="!!budgetKey" preset="card" :title="`${t('keys_budget')}: ${budgetKey}`" style="width: 400px" @update:show="budgetKey = null">
    <n-form>
      <n-form-item :label="t('keys_budget_limit')"><n-input-number v-model:value="budgetForm.daily_usd" :min="0.01" :step="0.5" style="width: 100%" /></n-form-item>
      <n-form-item :label="t('usage_on_exceed')">
        <n-select
          v-model:value="budgetForm.on_exceed"
          :options="[{ label: t('usage_downgrade'), value: 'downgrade' }, { label: t('usage_block'), value: 'block' }]"
        />
      </n-form-item>
    </n-form>
    <template #footer>
      <n-space justify="space-between">
        <n-button quaternary type="warning" @click="budgetKey && setBudget(budgetKey, { clear: true }).then(() => { budgetKey = null; msg.success(t('keys_budget_reset')) })">{{ t('keys_budget_default') }}</n-button>
        <n-space>
          <n-button @click="budgetKey = null">{{ t('cancel') }}</n-button>
          <n-button type="primary" @click="budgetKey && setBudget(budgetKey, { daily_usd: budgetForm.daily_usd, on_exceed: budgetForm.on_exceed }).then(() => { budgetKey = null; msg.success(t('keys_budget_saved')) })">{{ t('save') }}</n-button>
        </n-space>
      </n-space>
    </template>
  </n-modal>
</template>
