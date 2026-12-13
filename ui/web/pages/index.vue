<script setup lang="ts">
import { h, computed, onMounted } from 'vue'
import { NGrid, NGi, NCard, NStatistic, NDataTable, NTag, NProgress, NButton, NBadge, NSpace, type DataTableColumns } from 'naive-ui'
import type { ChainEntry, BudgetReport } from '~/types/api'
import { useGateway } from '~/composables/useGateway'
import { apiFetch } from '~/composables/useApi'

const { health, refresh } = useGateway()
const budget = ref<BudgetReport | null>(null)

onMounted(async () => {
  budget.value = await apiFetch<BudgetReport>('admin/budget').catch(() => null)
})

const ready = computed(() => (health.value?.chain ?? []).filter((c) => c.available).length)
const pct = computed(() => (budget.value?.daily_usd ? Math.min(100, Math.round((budget.value.spent_usd / budget.value.daily_usd) * 100)) : 0))

const columns: DataTableColumns<ChainEntry> = [
  { title: 'Ad', key: 'name', render: (r) => h('b', r.name) },
  {
    title: 'Tier',
    key: 'tier',
    render: (r) => h(NTag, { size: 'small', bordered: false, type: r.tier === 'paid' ? 'warning' : r.tier === 'free' ? 'success' : 'info' }, () => r.tier),
  },
  { title: 'Runtime', key: 'runtime' },
  { title: 'Model', key: 'model', render: (r) => h('code', r.model) },
  {
    title: 'Durum',
    key: 'available',
    render: (r) =>
      h(NSpace, { align: 'center', size: 6 }, () => [
        h(NBadge, { dot: true, type: r.available ? 'success' : 'error' }),
        h('span', r.available ? 'hazır' : r.reason ?? 'kapalı'),
      ]),
  },
]
</script>

<template>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px">
    <div>
      <h1 style="margin: 0; font-size: 22px">Dashboard</h1>
      <div style="opacity: 0.65">Gateway genel durumu</div>
    </div>
    <n-button @click="refresh">Yenile</n-button>
  </div>

  <n-grid :cols="4" :x-gap="14" :y-gap="14" responsive="screen" item-responsive style="margin-bottom: 20px">
    <n-gi span="4 m:2 l:1"><n-card><n-statistic label="Gateway" :value="health?.status ?? '—'" /></n-card></n-gi>
    <n-gi span="4 m:2 l:1"><n-card><n-statistic label="Hazır model" :value="`${ready} / ${health?.chain.length ?? 0}`" /></n-card></n-gi>
    <n-gi span="4 m:2 l:1"><n-card><n-statistic label="Memory oturumu" :value="health?.memory?.sessions ?? 0" /></n-card></n-gi>
    <n-gi span="4 m:2 l:1"><n-card><n-statistic label="Memory düğümü" :value="health?.memory?.nodes ?? 0" /></n-card></n-gi>
  </n-grid>

  <n-card v-if="budget" title="Günlük bütçe" size="small" style="margin-bottom: 20px">
    <div style="display: flex; justify-content: space-between; margin-bottom: 8px">
      <span><b>${{ budget.spent_usd.toFixed(4) }}</b> / {{ budget.daily_usd ? `$${budget.daily_usd.toFixed(2)}` : 'limitsiz' }}</span>
      <span style="opacity: 0.65">aşım: {{ budget.on_exceed }}</span>
    </div>
    <n-progress type="line" :percentage="pct" :status="pct > 90 ? 'error' : pct > 70 ? 'warning' : 'default'" :show-indicator="false" />
  </n-card>

  <n-card title="Model zinciri" size="small" content-style="padding: 0">
    <n-data-table :columns="columns" :data="health?.chain ?? []" :bordered="false" />
  </n-card>
</template>
