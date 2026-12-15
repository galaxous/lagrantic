<script setup lang="ts">
import { computed, onMounted, watch } from 'vue'
import {
  NGrid, NGi, NCard, NStatistic, NDataTable, NRadioGroup, NRadioButton, NSpace, NButton, NModal,
  NForm, NFormItem, NInputNumber, NSelect, useMessage, type DataTableColumns,
} from 'naive-ui'
import type { UsageRow } from '~/types/api'
import { useUsage } from '~/composables/useUsage'
import { useI18n } from '~/composables/useI18n'

const msg = useMessage()
const { t } = useI18n()
const { rows, budget, by, days, loading, load, saveBudget } = useUsage()

const metric = ref<'requests' | 'tokens' | 'cost'>('requests')
const showBudget = ref(false)
const bForm = reactive({ daily_usd: 0, on_exceed: 'downgrade' })

onMounted(load)
watch([by, days], load)

const tot = computed(() =>
  rows.value.reduce(
    (a, r) => ({ req: a.req + r.requests, pt: a.pt + r.prompt_tokens, ct: a.ct + r.completion_tokens, cost: a.cost + r.cost_usd }),
    { req: 0, pt: 0, ct: 0, cost: 0 },
  ),
)

function metricValue(r: UsageRow): number {
  if (metric.value === 'tokens') return r.prompt_tokens + r.completion_tokens
  if (metric.value === 'cost') return r.cost_usd
  return r.requests
}

function formatMetric(v: number): string {
  if (metric.value === 'cost') return `$${v.toFixed(4)}`
  if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(1)}M`
  if (v >= 1_000) return `${(v / 1_000).toFixed(1)}k`
  return String(v)
}

const chartItems = computed(() => {
  const list = [...rows.value]
  if (by.value === 'day') {
    list.sort((a, b) => a.name.localeCompare(b.name))
  } else {
    list.sort((a, b) => metricValue(b) - metricValue(a))
  }
  const sliced = list.slice(0, 14)
  const max = Math.max(...sliced.map(metricValue), 0)
  return sliced.map((r) => {
    const val = metricValue(r)
    return {
      row: r,
      label: r.name.length > 12 ? `${r.name.slice(0, 11)}…` : r.name,
      value: val,
      formatted: formatMetric(val),
      pct: max > 0 ? Math.max(4, Math.round((val / max) * 100)) : 0,
    }
  })
})

const columns = computed<DataTableColumns<UsageRow>>(() => [
  { title: t('col_name'), key: 'name' },
  { title: t('usage_requests'), key: 'requests', align: 'right' },
  { title: t('usage_prompt_tokens'), key: 'prompt_tokens', align: 'right' },
  { title: t('usage_completion_tokens'), key: 'completion_tokens', align: 'right' },
  { title: t('usage_cost_col'), key: 'cost_usd', align: 'right', render: (r) => `$${r.cost_usd.toFixed(4)}` },
])

function openBudget() {
  bForm.daily_usd = budget.value?.daily_usd ?? 0
  bForm.on_exceed = budget.value?.on_exceed ?? 'downgrade'
  showBudget.value = true
}

async function onSaveBudget() {
  await saveBudget(bForm.daily_usd, bForm.on_exceed)
  showBudget.value = false
  msg.success(t('usage_budget_updated'))
}
</script>

<template>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px; flex-wrap: wrap; gap: 12px">
    <div>
      <h1 style="margin: 0; font-size: 22px">{{ t('usage_title') }}</h1>
      <div style="opacity: 0.65">{{ t('usage_sub') }}</div>
    </div>
    <n-space>
      <n-radio-group v-model:value="by" size="small">
        <n-radio-button value="tier">{{ t('usage_by_tier') }}</n-radio-button>
        <n-radio-button value="key">{{ t('usage_by_key') }}</n-radio-button>
        <n-radio-button value="job">{{ t('usage_by_job') }}</n-radio-button>
        <n-radio-button value="day">{{ t('usage_by_day') }}</n-radio-button>
      </n-radio-group>
      <n-radio-group v-model:value="days" size="small">
        <n-radio-button :value="1">{{ t('range_today') }}</n-radio-button>
        <n-radio-button :value="7">{{ t('range_7d') }}</n-radio-button>
        <n-radio-button :value="30">{{ t('range_30d') }}</n-radio-button>
      </n-radio-group>
    </n-space>
  </div>

  <n-grid :cols="4" :x-gap="14" :y-gap="14" responsive="screen" item-responsive style="margin-bottom: 20px">
    <n-gi span="4 m:2 l:1"><n-card><n-statistic :label="t('usage_requests')" :value="tot.req" /></n-card></n-gi>
    <n-gi span="4 m:2 l:1"><n-card><n-statistic :label="t('usage_prompt_tokens')" :value="tot.pt" /></n-card></n-gi>
    <n-gi span="4 m:2 l:1"><n-card><n-statistic :label="t('usage_completion_tokens')" :value="tot.ct" /></n-card></n-gi>
    <n-gi span="4 m:2 l:1"><n-card><n-statistic :label="t('usage_cost')" :value="`$${tot.cost.toFixed(4)}`" /></n-card></n-gi>
  </n-grid>

  <n-card :title="t('usage_chart_title')" size="small" style="margin-bottom: 20px">
    <template #header-extra>
      <n-radio-group v-model:value="metric" size="small">
        <n-radio-button value="requests">{{ t('usage_requests') }}</n-radio-button>
        <n-radio-button value="tokens">{{ t('usage_tokens') }}</n-radio-button>
        <n-radio-button value="cost">{{ t('usage_cost') }}</n-radio-button>
      </n-radio-group>
    </template>
    <div v-if="!chartItems.length" style="opacity: 0.55; text-align: center; padding: 36px 0; font-size: 13px">
      {{ t('usage_chart_empty') }}
    </div>
    <svg v-else :viewBox="`0 0 ${Math.max(420, chartItems.length * 76)} 190`" style="width: 100%; height: 190px; display: block">
      <line x1="8" y1="30" :x2="Math.max(412, chartItems.length * 76 - 8)" y2="30" stroke="currentColor" stroke-opacity="0.08" />
      <line x1="8" y1="90" :x2="Math.max(412, chartItems.length * 76 - 8)" y2="90" stroke="currentColor" stroke-opacity="0.08" />
      <line x1="8" y1="150" :x2="Math.max(412, chartItems.length * 76 - 8)" y2="150" stroke="currentColor" stroke-opacity="0.16" />
      <g
        v-for="(item, idx) in chartItems"
        :key="item.row.name"
        :transform="`translate(${idx * (Math.max(420, chartItems.length * 76) / chartItems.length)}, 0)`"
      >
        <rect
          :x="(Math.max(420, chartItems.length * 76) / chartItems.length - 36) / 2"
          :y="150 - (item.pct / 100) * 116"
          width="36"
          :height="Math.max(3, (item.pct / 100) * 116)"
          rx="5"
          fill="#1d63ed"
          fill-opacity="0.88"
        >
          <title>{{ `${item.row.name}: ${item.row.requests} req · ${item.row.prompt_tokens + item.row.completion_tokens} tok · $${item.row.cost_usd.toFixed(4)}` }}</title>
        </rect>
        <text
          :x="(Math.max(420, chartItems.length * 76) / chartItems.length) / 2"
          :y="144 - (item.pct / 100) * 116"
          text-anchor="middle"
          fill="currentColor"
          fill-opacity="0.72"
          font-size="11"
        >
          {{ item.formatted }}
        </text>
        <text
          :x="(Math.max(420, chartItems.length * 76) / chartItems.length) / 2"
          y="170"
          text-anchor="middle"
          fill="currentColor"
          fill-opacity="0.65"
          font-size="11"
        >
          {{ item.label }}
        </text>
      </g>
    </svg>
  </n-card>

  <n-card content-style="padding: 0" style="margin-bottom: 20px">
    <n-data-table :columns="columns" :data="rows" :loading="loading" :bordered="false" />
  </n-card>

  <n-card v-if="budget" size="small">
    <div style="display: flex; justify-content: space-between; align-items: center">
      <span>
        {{ t('usage_spent') }} <b>${{ budget.spent_usd.toFixed(4) }}</b> · {{ t('usage_limit') }}
        <b>{{ budget.daily_usd ? `$${budget.daily_usd.toFixed(2)}` : t('usage_none') }}</b> · {{ t('dash_on_exceed') }}
        <b>{{ budget.on_exceed }}</b>
      </span>
      <n-button size="small" @click="openBudget">{{ t('edit') }}</n-button>
    </div>
  </n-card>

  <n-modal v-model:show="showBudget" preset="card" :title="t('dash_daily_budget')" style="width: 400px">
    <n-form>
      <n-form-item :label="t('usage_daily_limit')"><n-input-number v-model:value="bForm.daily_usd" :min="0" :step="0.5" style="width: 100%" /></n-form-item>
      <n-form-item :label="t('usage_on_exceed')">
        <n-select
          v-model:value="bForm.on_exceed"
          :options="[{ label: t('usage_downgrade'), value: 'downgrade' }, { label: t('usage_block'), value: 'block' }]"
        />
      </n-form-item>
    </n-form>
    <template #footer>
      <n-space justify="end">
        <n-button @click="showBudget = false">{{ t('cancel') }}</n-button>
        <n-button type="primary" @click="onSaveBudget">{{ t('save') }}</n-button>
      </n-space>
    </template>
  </n-modal>
</template>
