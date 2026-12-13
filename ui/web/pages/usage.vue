<script setup lang="ts">
import { computed, onMounted, watch } from 'vue'
import { NGrid, NGi, NCard, NStatistic, NDataTable, NRadioGroup, NRadioButton, NSpace, NButton, NModal, NForm, NFormItem, NInputNumber, NSelect, useMessage, type DataTableColumns } from 'naive-ui'
import type { UsageRow } from '~/types/api'
import { useUsage } from '~/composables/useUsage'

const msg = useMessage()
const { rows, budget, by, days, loading, load, saveBudget } = useUsage()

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

const columns: DataTableColumns<UsageRow> = [
  { title: 'Ad', key: 'name' },
  { title: 'İstek', key: 'requests', align: 'right' },
  { title: 'Prompt token', key: 'prompt_tokens', align: 'right' },
  { title: 'Completion token', key: 'completion_tokens', align: 'right' },
  { title: 'Maliyet ($)', key: 'cost_usd', align: 'right', render: (r) => `$${r.cost_usd.toFixed(4)}` },
]

function openBudget() {
  bForm.daily_usd = budget.value?.daily_usd ?? 0
  bForm.on_exceed = budget.value?.on_exceed ?? 'downgrade'
  showBudget.value = true
}

async function onSaveBudget() {
  await saveBudget(bForm.daily_usd, bForm.on_exceed)
  showBudget.value = false
  msg.success('Bütçe güncellendi')
}
</script>

<template>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px">
    <div>
      <h1 style="margin: 0; font-size: 22px">Kullanım</h1>
      <div style="opacity: 0.65">İstek, token ve maliyet dağılımı</div>
    </div>
    <n-space>
      <n-radio-group v-model:value="by" size="small">
        <n-radio-button value="tier">Model</n-radio-button>
        <n-radio-button value="key">Anahtar</n-radio-button>
        <n-radio-button value="job">İş</n-radio-button>
        <n-radio-button value="day">Gün</n-radio-button>
      </n-radio-group>
      <n-radio-group v-model:value="days" size="small">
        <n-radio-button :value="1">Bugün</n-radio-button>
        <n-radio-button :value="7">7 gün</n-radio-button>
        <n-radio-button :value="30">30 gün</n-radio-button>
      </n-radio-group>
    </n-space>
  </div>

  <n-grid :cols="4" :x-gap="14" :y-gap="14" responsive="screen" item-responsive style="margin-bottom: 20px">
    <n-gi span="4 m:2 l:1"><n-card><n-statistic label="İstek" :value="tot.req" /></n-card></n-gi>
    <n-gi span="4 m:2 l:1"><n-card><n-statistic label="Prompt token" :value="tot.pt" /></n-card></n-gi>
    <n-gi span="4 m:2 l:1"><n-card><n-statistic label="Completion token" :value="tot.ct" /></n-card></n-gi>
    <n-gi span="4 m:2 l:1"><n-card><n-statistic label="Maliyet" :value="`$${tot.cost.toFixed(4)}`" /></n-card></n-gi>
  </n-grid>

  <n-card content-style="padding: 0" style="margin-bottom: 20px">
    <n-data-table :columns="columns" :data="rows" :loading="loading" :bordered="false" />
  </n-card>

  <n-card v-if="budget" size="small">
    <div style="display: flex; justify-content: space-between; align-items: center">
      <span>Harcanan <b>${{ budget.spent_usd.toFixed(4) }}</b> · limit <b>{{ budget.daily_usd ? `$${budget.daily_usd.toFixed(2)}` : 'yok' }}</b> · aşım <b>{{ budget.on_exceed }}</b></span>
      <n-button size="small" @click="openBudget">Düzenle</n-button>
    </div>
  </n-card>

  <n-modal v-model:show="showBudget" preset="card" title="Günlük bütçe" style="width: 400px">
    <n-form>
      <n-form-item label="Günlük limit (USD, 0 = limitsiz)"><n-input-number v-model:value="bForm.daily_usd" :min="0" :step="0.5" style="width: 100%" /></n-form-item>
      <n-form-item label="Aşılınca">
        <n-select v-model:value="bForm.on_exceed" :options="[{ label: 'Ucuz modele düş', value: 'downgrade' }, { label: 'Engelle', value: 'block' }]" />
      </n-form-item>
    </n-form>
    <template #footer>
      <n-space justify="end">
        <n-button @click="showBudget = false">Vazgeç</n-button>
        <n-button type="primary" @click="onSaveBudget">Kaydet</n-button>
      </n-space>
    </template>
  </n-modal>
</template>
