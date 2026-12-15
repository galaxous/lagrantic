<script setup lang="ts">
import { h, computed, onMounted } from 'vue'
import { NGrid, NGi, NCard, NStatistic, NDataTable, NTag, NProgress, NButton, NBadge, NSpace, type DataTableColumns } from 'naive-ui'
import type { ChainEntry, BudgetReport } from '~/types/api'
import { useGateway } from '~/composables/useGateway'
import { apiFetch } from '~/composables/useApi'
import { useI18n } from '~/composables/useI18n'

const { health, refresh } = useGateway()
const { t } = useI18n()
const budget = ref<BudgetReport | null>(null)

onMounted(async () => {
  budget.value = await apiFetch<BudgetReport>('admin/budget').catch(() => null)
})

const ready = computed(() => (health.value?.chain ?? []).filter((c) => c.available).length)
const pct = computed(() => (budget.value?.daily_usd ? Math.min(100, Math.round((budget.value.spent_usd / budget.value.daily_usd) * 100)) : 0))

const columns = computed<DataTableColumns<ChainEntry>>(() => [
  { title: t('col_name'), key: 'name', render: (r) => h('b', r.name) },
  {
    title: t('col_tier'),
    key: 'tier',
    render: (r) => h(NTag, { size: 'small', bordered: false, type: r.tier === 'paid' ? 'warning' : r.tier === 'free' ? 'success' : 'info' }, () => r.tier),
  },
  { title: t('col_runtime'), key: 'runtime' },
  { title: t('col_model'), key: 'model', render: (r) => h('code', r.model) },
  {
    title: t('col_status'),
    key: 'available',
    render: (r) =>
      h(NSpace, { align: 'center', size: 6 }, () => [
        h(NBadge, { dot: true, type: r.available ? 'success' : 'error' }),
        h('span', r.available ? t('status_ready') : r.reason ?? t('status_off')),
      ]),
  },
])
</script>

<template>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px">
    <div>
      <h1 style="margin: 0; font-size: 22px">{{ t('dash_title') }}</h1>
      <div style="opacity: 0.65">{{ t('dash_sub') }}</div>
    </div>
    <n-button @click="refresh">{{ t('refresh') }}</n-button>
  </div>

  <n-grid :cols="4" :x-gap="14" :y-gap="14" responsive="screen" item-responsive style="margin-bottom: 20px">
    <n-gi span="4 m:2 l:1"><n-card><n-statistic label="Gateway" :value="health?.status ?? '—'" /></n-card></n-gi>
    <n-gi span="4 m:2 l:1"><n-card><n-statistic :label="t('dash_ready_models')" :value="`${ready} / ${health?.chain.length ?? 0}`" /></n-card></n-gi>
    <n-gi span="4 m:2 l:1"><n-card><n-statistic :label="t('dash_mem_sessions')" :value="health?.memory?.sessions ?? 0" /></n-card></n-gi>
    <n-gi span="4 m:2 l:1"><n-card><n-statistic :label="t('dash_mem_nodes')" :value="health?.memory?.nodes ?? 0" /></n-card></n-gi>
  </n-grid>

  <n-card v-if="budget" :title="t('dash_daily_budget')" size="small" style="margin-bottom: 20px">
    <div style="display: flex; justify-content: space-between; margin-bottom: 8px">
      <span><b>${{ budget.spent_usd.toFixed(4) }}</b> / {{ budget.daily_usd ? `$${budget.daily_usd.toFixed(2)}` : t('dash_unlimited') }}</span>
      <span style="opacity: 0.65">{{ t('dash_on_exceed') }}: {{ budget.on_exceed }}</span>
    </div>
    <n-progress type="line" :percentage="pct" :status="pct > 90 ? 'error' : pct > 70 ? 'warning' : 'default'" :show-indicator="false" />
  </n-card>

  <n-card :title="t('dash_chain')" size="small" content-style="padding: 0">
    <n-data-table :columns="columns" :data="health?.chain ?? []" :bordered="false" />
  </n-card>
</template>
