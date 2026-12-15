<script setup lang="ts">
import { h, computed, onMounted, watch } from 'vue'
import { NCard, NDataTable, NTag, NRadioGroup, NRadioButton, NButton, NSpace, type DataTableColumns } from 'naive-ui'
import { useAudit, type AuditRow } from '~/composables/useAudit'
import { useGateway } from '~/composables/useGateway'
import { useI18n } from '~/composables/useI18n'

const { search } = useGateway()
const { t, dateLocale } = useI18n()
const { rows, hours, loading, error, load } = useAudit()

onMounted(load)
watch(hours, load)

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return q ? rows.value.filter((r) => [r.key, r.method, r.path, r.client, r.tool].join(' ').toLowerCase().includes(q)) : rows.value
})

const columns = computed<DataTableColumns<AuditRow>>(() => [
  { title: t('audit_time'), key: 'ts', width: 160, render: (r) => new Date(r.ts * 1000).toLocaleString(dateLocale.value) },
  { title: t('audit_key'), key: 'key', render: (r) => h('b', r.key) },
  { title: t('audit_method'), key: 'method', width: 80, render: (r) => h(NTag, { size: 'small', bordered: false }, () => r.method) },
  { title: t('audit_path'), key: 'path', render: (r) => h('code', r.path) },
  {
    title: t('col_status'),
    key: 'status',
    width: 80,
    render: (r) => h(NTag, { size: 'small', type: r.status < 400 ? 'success' : 'error', bordered: false }, () => String(r.status)),
  },
  { title: t('audit_client'), key: 'client', render: (r) => [r.client, r.tool].filter(Boolean).join(' · ') || '—' },
])
</script>

<template>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px">
    <div>
      <h1 style="margin: 0; font-size: 22px">{{ t('audit_title') }}</h1>
      <div style="opacity: 0.65">{{ t('audit_sub') }}</div>
    </div>
    <n-space>
      <n-radio-group v-model:value="hours" size="small">
        <n-radio-button :value="1">{{ t('audit_1h') }}</n-radio-button>
        <n-radio-button :value="24">{{ t('audit_24h') }}</n-radio-button>
        <n-radio-button :value="168">{{ t('range_7d') }}</n-radio-button>
      </n-radio-group>
      <n-button size="small" @click="load">{{ t('refresh') }}</n-button>
    </n-space>
  </div>

  <n-card content-style="padding: 0">
    <n-data-table :columns="columns" :data="filtered" :loading="loading" :bordered="false" />
  </n-card>
  <div v-if="error" style="color: #d1332a; margin-top: 12px">{{ error }}</div>
</template>
