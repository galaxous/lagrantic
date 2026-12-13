<script setup lang="ts">
import { h, computed, onMounted, watch } from 'vue'
import { NGrid, NGi, NCard, NStatistic, NDataTable, NProgress, NRadioGroup, NRadioButton, NDrawer, NDrawerContent, NSpin, type DataTableColumns } from 'naive-ui'
import type { MemorySession, MemoryStatRow } from '~/types/api'
import { useMemory } from '~/composables/useMemory'
import { useGateway } from '~/composables/useGateway'

const { health, search } = useGateway()
const { stats, sessions, days, loading, activeSession, drawerOpen, drawerLoading, load, openSession } = useMemory()

onMounted(load)
watch(days, load)

const filteredSessions = computed(() => {
  const q = search.value.trim().toLowerCase()
  return q ? sessions.value.filter((s) => s.session_id.toLowerCase().includes(q)) : sessions.value
})

const statCols: DataTableColumns<MemoryStatRow> = [
  { title: 'Kaynak', key: 'source', render: (r) => h('b', r.source) },
  { title: 'Sorgu', key: 'queries', align: 'right' },
  { title: 'İsabet', key: 'hits', align: 'right' },
  { title: 'İsabet oranı', key: 'hit_rate_pct', render: (r) => h(NProgress, { type: 'line', percentage: r.hit_rate_pct || 0 }) },
  { title: 'Ort. düğüm', key: 'avg_nodes', align: 'right' },
  { title: 'Tahmini token', key: 'total_est_tokens', align: 'right' },
]

const sesCols: DataTableColumns<MemorySession> = [
  { title: 'Oturum', key: 'session_id', render: (r) => h('code', r.session_id) },
  { title: 'Düğüm', key: 'nodes', align: 'right' },
  { title: 'Son etkinlik', key: 'last_activity', render: (r) => new Date(r.last_activity * 1000).toLocaleString('tr-TR') },
]
</script>

<template>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px">
    <div>
      <h1 style="margin: 0; font-size: 22px">Memory</h1>
      <div style="opacity: 0.65">Bağlam grafiği, isabet oranı ve oturumlar</div>
    </div>
    <n-radio-group v-model:value="days" size="small">
      <n-radio-button :value="1">Bugün</n-radio-button>
      <n-radio-button :value="7">7 gün</n-radio-button>
      <n-radio-button :value="30">30 gün</n-radio-button>
    </n-radio-group>
  </div>

  <n-grid :cols="3" :x-gap="14" :y-gap="14" style="margin-bottom: 20px">
    <n-gi><n-card><n-statistic label="Oturum" :value="health?.memory?.sessions ?? 0" /></n-card></n-gi>
    <n-gi><n-card><n-statistic label="Düğüm" :value="health?.memory?.nodes ?? 0" /></n-card></n-gi>
    <n-gi><n-card><n-statistic label="Bağlantı" :value="health?.memory?.edges ?? 0" /></n-card></n-gi>
  </n-grid>

  <n-card title="Bağlam sorguları" size="small" content-style="padding: 0" style="margin-bottom: 20px">
    <n-data-table :columns="statCols" :data="stats" :loading="loading" :bordered="false" />
  </n-card>

  <n-card title="Oturumlar" size="small" content-style="padding: 0">
    <n-data-table
      :columns="sesCols"
      :data="filteredSessions"
      :loading="loading"
      :bordered="false"
      :row-props="(r: MemorySession) => ({ style: 'cursor:pointer', onClick: () => openSession(r.session_id) })"
    />
  </n-card>

  <n-drawer v-model:show="drawerOpen" :width="520">
    <n-drawer-content :title="activeSession?.session_id ?? 'Oturum'" closable>
      <n-spin v-if="drawerLoading" />
      <template v-else-if="activeSession">
        <p style="opacity: 0.65">{{ activeSession.nodes.length }} düğüm · {{ activeSession.edges.length }} bağlantı</p>
        <n-card v-for="n in activeSession.nodes" :key="n.id" size="small" style="margin-bottom: 10px">
          <div style="font-size: 11px; font-weight: 600; text-transform: uppercase; opacity: 0.6; margin-bottom: 4px">{{ n.role }}</div>
          <pre style="margin: 0; white-space: pre-wrap; word-break: break-word; font-size: 12px">{{ n.content.slice(0, 1500) }}</pre>
        </n-card>
      </template>
    </n-drawer-content>
  </n-drawer>
</template>
