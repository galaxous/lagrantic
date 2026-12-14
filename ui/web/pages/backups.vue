<script setup lang="ts">
import { onMounted } from 'vue'
import { NCard, NDataTable, NDescriptions, NDescriptionsItem, NButton, NSpace, useMessage, type DataTableColumns } from 'naive-ui'
import { useBackups, type BackupRow } from '~/composables/useBackups'

const msg = useMessage()
const { rows, schedule, loading, creating, error, load, create } = useBackups()
onMounted(load)

async function onCreate() {
  try {
    const res = await create()
    msg.success(`Yedek alındı (${(res.size_bytes / 1024).toFixed(1)} KB, integrity: ${res.integrity})`)
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  }
}

const columns: DataTableColumns<BackupRow> = [
  { title: 'Dosya', key: 'name', render: (r) => r.name ?? r.path ?? '—' },
  {
    title: 'Boyut',
    key: 'size_bytes',
    align: 'right',
    render: (r) => (r.size_bytes != null ? `${(r.size_bytes / 1024).toFixed(1)} KB` : '—'),
  },
  {
    title: 'Tarih',
    key: 'modified',
    render: (r) => r.modified ?? (r.mtime ? new Date(r.mtime * 1000).toLocaleString('tr-TR') : '—'),
  },
]
</script>

<template>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px">
    <div>
      <h1 style="margin: 0; font-size: 22px">Yedekler</h1>
      <div style="opacity: 0.65">SQLite yedekleme zamanlaması ve mevcut yedekler</div>
    </div>
    <n-space>
      <n-button size="small" type="primary" :loading="creating" @click="onCreate">Şimdi yedek al</n-button>
      <n-button size="small" @click="load">Yenile</n-button>
    </n-space>
  </div>

  <n-card v-if="schedule" title="Zamanlama" size="small" style="margin-bottom: 16px">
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
