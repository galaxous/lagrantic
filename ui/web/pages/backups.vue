<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { NCard, NDataTable, NDescriptions, NDescriptionsItem, NButton, NSpace, useMessage, type DataTableColumns } from 'naive-ui'
import { useBackups, type BackupRow } from '~/composables/useBackups'
import { useI18n } from '~/composables/useI18n'

const msg = useMessage()
const { t, dateLocale } = useI18n()
const { rows, schedule, loading, creating, error, load, create } = useBackups()
onMounted(load)

async function onCreate() {
  try {
    const res = await create()
    msg.success(`${t('backups_created')} (${(res.size_bytes / 1024).toFixed(1)} KB, integrity: ${res.integrity})`)
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  }
}

const columns = computed<DataTableColumns<BackupRow>>(() => [
  { title: t('backups_file'), key: 'name', render: (r) => r.name ?? r.path ?? '—' },
  {
    title: t('backups_size'),
    key: 'size_bytes',
    align: 'right',
    render: (r) => (r.size_bytes != null ? `${(r.size_bytes / 1024).toFixed(1)} KB` : '—'),
  },
  {
    title: t('backups_date'),
    key: 'modified',
    render: (r) => r.modified ?? (r.mtime ? new Date(r.mtime * 1000).toLocaleString(dateLocale.value) : '—'),
  },
])
</script>

<template>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px">
    <div>
      <h1 style="margin: 0; font-size: 22px">{{ t('backups_title') }}</h1>
      <div style="opacity: 0.65">{{ t('backups_sub') }}</div>
    </div>
    <n-space>
      <n-button size="small" type="primary" :loading="creating" @click="onCreate">{{ t('backups_now') }}</n-button>
      <n-button size="small" @click="load">{{ t('refresh') }}</n-button>
    </n-space>
  </div>

  <n-card v-if="schedule" :title="t('backups_schedule')" size="small" style="margin-bottom: 16px">
    <n-descriptions bordered :column="2" label-placement="left">
      <n-descriptions-item v-for="(v, k) in schedule" :key="k" :label="String(k)">
        {{ typeof v === 'object' ? JSON.stringify(v) : String(v) }}
      </n-descriptions-item>
    </n-descriptions>
  </n-card>

  <n-card content-style="padding: 0">
    <n-data-table :columns="columns" :data="rows" :loading="loading" :bordered="false" />
  </n-card>
  <div v-if="error" style="color: #d1332a; margin-top: 12px">{{ error }}</div>
</template>
