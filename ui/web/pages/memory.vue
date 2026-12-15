<script setup lang="ts">
import { h, computed, onMounted, watch } from 'vue'
import {
  NGrid, NGi, NCard, NStatistic, NDataTable, NProgress, NRadioGroup, NRadioButton,
  NDrawer, NDrawerContent, NSpin, NInput, NButton, NSpace, NTag, NSelect, NModal,
  NForm, NFormItem, NPopconfirm, useMessage, type DataTableColumns,
} from 'naive-ui'
import type { MemorySession, MemoryStatRow } from '~/types/api'
import { useMemory } from '~/composables/useMemory'
import { useGateway } from '~/composables/useGateway'
import { useI18n } from '~/composables/useI18n'

const msg = useMessage()
const { t, dateLocale } = useI18n()
const { health, search } = useGateway()
const {
  stats, sessions, days, loading, activeSession, drawerOpen, drawerLoading,
  searchResults, searching, load, openSession, searchContext, addNode, forgetNode, forgetSession,
} = useMemory()

const memQuery = ref('')
const roleFilter = ref<string>('all')
const showAdd = ref(false)
const savingNode = ref(false)
const nodeForm = reactive({ session_id: 'default', role: 'note', content: '' })

onMounted(load)
watch(days, load)
watch(activeSession, () => {
  roleFilter.value = 'all'
})

const filteredSessions = computed(() => {
  const q = search.value.trim().toLowerCase()
  return q ? sessions.value.filter((s) => s.session_id.toLowerCase().includes(q)) : sessions.value
})

const drawerRoleOptions = computed(() => {
  const roles = Array.from(new Set((activeSession.value?.nodes ?? []).map((n) => n.role)))
  return [{ label: t('mem_all_roles'), value: 'all' }, ...roles.map((r) => ({ label: r, value: r }))]
})

const filteredDrawerNodes = computed(() => {
  const nodes = activeSession.value?.nodes ?? []
  return roleFilter.value === 'all' ? nodes : nodes.filter((n) => n.role === roleFilter.value)
})

const roleTagType = (role: string): 'success' | 'info' | 'warning' | 'default' => {
  if (role === 'decision') return 'warning'
  if (role === 'fact') return 'success'
  if (role === 'note') return 'info'
  return 'default'
}

function openAddModal(sessionId?: string) {
  nodeForm.session_id = sessionId || activeSession.value?.session_id || sessions.value[0]?.session_id || 'default'
  nodeForm.role = 'note'
  nodeForm.content = ''
  showAdd.value = true
}

async function onAddNode() {
  if (!nodeForm.session_id.trim() || !nodeForm.content.trim()) {
    msg.warning(t('mem_required'))
    return
  }
  savingNode.value = true
  try {
    await addNode({
      session_id: nodeForm.session_id.trim(),
      role: nodeForm.role,
      content: nodeForm.content.trim(),
    })
    showAdd.value = false
    msg.success(t('mem_added'))
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  } finally {
    savingNode.value = false
  }
}

async function onForgetNode(sessionId: string, nodeId: string) {
  try {
    await forgetNode(sessionId, nodeId)
    msg.success(t('mem_node_deleted'))
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  }
}

async function onForgetSession(sessionId: string) {
  try {
    await forgetSession(sessionId)
    msg.success(t('mem_session_deleted'))
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  }
}

const statCols = computed<DataTableColumns<MemoryStatRow>>(() => [
  { title: t('mem_col_source'), key: 'source', render: (r) => h('b', r.source) },
  { title: t('mem_col_queries'), key: 'queries', align: 'right' },
  { title: t('mem_col_hits'), key: 'hits', align: 'right' },
  { title: t('mem_col_hit_rate'), key: 'hit_rate_pct', render: (r) => h(NProgress, { type: 'line', percentage: r.hit_rate_pct || 0 }) },
  { title: t('mem_col_avg_nodes'), key: 'avg_nodes', align: 'right' },
  { title: t('mem_col_est_tokens'), key: 'total_est_tokens', align: 'right' },
])

const sesCols = computed<DataTableColumns<MemorySession>>(() => [
  { title: t('mem_col_session'), key: 'session_id', render: (r) => h('code', r.session_id) },
  { title: t('mem_nodes'), key: 'nodes', align: 'right' },
  { title: t('mem_col_last_activity'), key: 'last_activity', render: (r) => new Date(r.last_activity * 1000).toLocaleString(dateLocale.value) },
])
</script>

<template>
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px">
    <div>
      <h1 style="margin: 0; font-size: 22px">{{ t('mem_title') }}</h1>
      <div style="opacity: 0.65">{{ t('mem_sub') }}</div>
    </div>
    <n-space align="center">
      <n-button size="small" type="primary" @click="openAddModal()">{{ t('mem_add_node') }}</n-button>
      <n-radio-group v-model:value="days" size="small">
        <n-radio-button :value="1">{{ t('range_today') }}</n-radio-button>
        <n-radio-button :value="7">{{ t('range_7d') }}</n-radio-button>
        <n-radio-button :value="30">{{ t('range_30d') }}</n-radio-button>
      </n-radio-group>
    </n-space>
  </div>

  <n-grid :cols="3" :x-gap="14" :y-gap="14" style="margin-bottom: 20px">
    <n-gi><n-card><n-statistic :label="t('mem_sessions')" :value="health?.memory?.sessions ?? 0" /></n-card></n-gi>
    <n-gi><n-card><n-statistic :label="t('mem_nodes')" :value="health?.memory?.nodes ?? 0" /></n-card></n-gi>
    <n-gi><n-card><n-statistic :label="t('mem_edges')" :value="health?.memory?.edges ?? 0" /></n-card></n-gi>
  </n-grid>

  <n-card :title="t('mem_search_title')" size="small" style="margin-bottom: 20px">
    <n-space>
      <n-input v-model:value="memQuery" :placeholder="t('mem_search_placeholder')" style="width: 340px" @keyup.enter="searchContext(memQuery)" />
      <n-button type="primary" :loading="searching" @click="searchContext(memQuery)">{{ t('mem_search_btn') }}</n-button>
    </n-space>
    <div v-if="searchResults.length" style="margin-top: 12px">
      <n-card v-for="(r, i) in searchResults" :key="r.id || i" size="small" style="margin-bottom: 8px">
        <div style="font-size: 11px; opacity: 0.65; margin-bottom: 4px">{{ r.session_id ?? '' }} · {{ r.role ?? 'node' }}</div>
        <pre style="margin: 0; white-space: pre-wrap; font-size: 12px">{{ String(r.content).slice(0, 500) }}</pre>
      </n-card>
    </div>
  </n-card>

  <n-card :title="t('mem_queries_title')" size="small" content-style="padding: 0" style="margin-bottom: 20px">
    <n-data-table :columns="statCols" :data="stats" :loading="loading" :bordered="false" />
  </n-card>

  <n-card :title="t('mem_sessions')" size="small" content-style="padding: 0">
    <n-data-table
      :columns="sesCols"
      :data="filteredSessions"
      :loading="loading"
      :bordered="false"
      :row-props="(r: MemorySession) => ({ style: 'cursor:pointer', onClick: () => openSession(r.session_id) })"
    />
  </n-card>

  <n-drawer v-model:show="drawerOpen" :width="560">
    <n-drawer-content :title="activeSession?.session_id ?? t('mem_col_session')" closable>
      <n-spin v-if="drawerLoading" />
      <template v-else-if="activeSession">
        <div style="display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 12px; flex-wrap: wrap">
          <span style="opacity: 0.65">
            {{ filteredDrawerNodes.length }} / {{ activeSession.nodes.length }} {{ t('nodes_suffix') }} · {{ activeSession.edges.length }} {{ t('mem_edges').toLowerCase() }}
          </span>
          <n-space align="center" size="small">
            <n-select v-model:value="roleFilter" :options="drawerRoleOptions" size="tiny" style="width: 130px" />
            <n-button size="tiny" type="primary" secondary @click="openAddModal(activeSession.session_id)">+ {{ t('add') }}</n-button>
            <n-popconfirm @positive-click="onForgetSession(activeSession.session_id)">
              <template #trigger>
                <n-button size="tiny" type="error">{{ t('mem_delete_session') }}</n-button>
              </template>
              {{ t('mem_confirm_session') }}
            </n-popconfirm>
          </n-space>
        </div>
        <n-card v-for="n in filteredDrawerNodes" :key="n.id" size="small" style="margin-bottom: 10px">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px">
            <n-tag size="tiny" :bordered="false" :type="roleTagType(n.role)">{{ n.role }}</n-tag>
            <n-popconfirm @positive-click="onForgetNode(activeSession.session_id, n.id)">
              <template #trigger>
                <n-button size="tiny" quaternary type="error">{{ t('delete') }}</n-button>
              </template>
              {{ t('mem_confirm_node') }}
            </n-popconfirm>
          </div>
          <pre style="margin: 0; white-space: pre-wrap; word-break: break-word; font-size: 12px">{{ n.content.slice(0, 1500) }}</pre>
        </n-card>
      </template>
    </n-drawer-content>
  </n-drawer>

  <n-modal v-model:show="showAdd" preset="card" :title="t('mem_modal_title')" style="width: 480px">
    <n-form label-placement="top">
      <n-form-item :label="`${t('mem_col_session')} (session_id)`">
        <n-input v-model:value="nodeForm.session_id" placeholder="project:middle-agentic-..." />
      </n-form-item>
      <n-form-item :label="t('mem_role')">
        <n-select
          v-model:value="nodeForm.role"
          :options="[
            { label: t('mem_role_decision'), value: 'decision' },
            { label: t('mem_role_fact'), value: 'fact' },
            { label: t('mem_role_note'), value: 'note' },
          ]"
        />
      </n-form-item>
      <n-form-item :label="t('mem_content')">
        <n-input v-model:value="nodeForm.content" type="textarea" :autosize="{ minRows: 3, maxRows: 8 }" :placeholder="t('mem_content_placeholder')" />
      </n-form-item>
    </n-form>
    <template #footer>
      <n-space justify="end">
        <n-button @click="showAdd = false">{{ t('cancel') }}</n-button>
        <n-button type="primary" :loading="savingNode" @click="onAddNode">{{ t('save') }}</n-button>
      </n-space>
    </template>
  </n-modal>
</template>
