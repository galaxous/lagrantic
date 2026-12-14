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

const msg = useMessage()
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
  return [{ label: 'Tüm roller', value: 'all' }, ...roles.map((r) => ({ label: r, value: r }))]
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
    msg.warning('Oturum ve içerik zorunlu')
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
    msg.success('Memory kaydı eklendi')
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  } finally {
    savingNode.value = false
  }
}

async function onForgetNode(sessionId: string, nodeId: string) {
  try {
    await forgetNode(sessionId, nodeId)
    msg.success('Düğüm silindi')
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  }
}

async function onForgetSession(sessionId: string) {
  try {
    await forgetSession(sessionId)
    msg.success('Oturum silindi')
  } catch (e: unknown) {
    msg.error(e instanceof Error ? e.message : String(e))
  }
}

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
    <n-space align="center">
      <n-button size="small" type="primary" @click="openAddModal()">Kayıt ekle</n-button>
      <n-radio-group v-model:value="days" size="small">
        <n-radio-button :value="1">Bugün</n-radio-button>
        <n-radio-button :value="7">7 gün</n-radio-button>
        <n-radio-button :value="30">30 gün</n-radio-button>
      </n-radio-group>
    </n-space>
  </div>

  <n-grid :cols="3" :x-gap="14" :y-gap="14" style="margin-bottom: 20px">
    <n-gi><n-card><n-statistic label="Oturum" :value="health?.memory?.sessions ?? 0" /></n-card></n-gi>
    <n-gi><n-card><n-statistic label="Düğüm" :value="health?.memory?.nodes ?? 0" /></n-card></n-gi>
    <n-gi><n-card><n-statistic label="Bağlantı" :value="health?.memory?.edges ?? 0" /></n-card></n-gi>
  </n-grid>

  <n-card title="Memory Arama" size="small" style="margin-bottom: 20px">
    <n-space>
      <n-input v-model:value="memQuery" placeholder="Memory içinde ara…" style="width: 340px" @keyup.enter="searchContext(memQuery)" />
      <n-button type="primary" :loading="searching" @click="searchContext(memQuery)">Ara</n-button>
    </n-space>
    <div v-if="searchResults.length" style="margin-top: 12px">
      <n-card v-for="(r, i) in searchResults" :key="r.id || i" size="small" style="margin-bottom: 8px">
        <div style="font-size: 11px; opacity: 0.65; margin-bottom: 4px">{{ r.session_id ?? '' }} · {{ r.role ?? 'node' }}</div>
        <pre style="margin: 0; white-space: pre-wrap; font-size: 12px">{{ String(r.content).slice(0, 500) }}</pre>
      </n-card>
    </div>
  </n-card>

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

  <n-drawer v-model:show="drawerOpen" :width="560">
    <n-drawer-content :title="activeSession?.session_id ?? 'Oturum'" closable>
      <n-spin v-if="drawerLoading" />
      <template v-else-if="activeSession">
        <div style="display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 12px; flex-wrap: wrap">
          <span style="opacity: 0.65">{{ filteredDrawerNodes.length }} / {{ activeSession.nodes.length }} düğüm · {{ activeSession.edges.length }} bağlantı</span>
          <n-space align="center" size="small">
            <n-select v-model:value="roleFilter" :options="drawerRoleOptions" size="tiny" style="width: 130px" />
            <n-button size="tiny" type="primary" secondary @click="openAddModal(activeSession.session_id)">+ Ekle</n-button>
            <n-popconfirm @positive-click="onForgetSession(activeSession.session_id)">
              <template #trigger>
                <n-button size="tiny" type="error">Oturumu sil</n-button>
              </template>
              Bu oturumdaki tüm düğümler silinsin mi?
            </n-popconfirm>
          </n-space>
        </div>
        <n-card v-for="n in filteredDrawerNodes" :key="n.id" size="small" style="margin-bottom: 10px">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px">
            <n-tag size="tiny" :bordered="false" :type="roleTagType(n.role)">{{ n.role }}</n-tag>
            <n-popconfirm @positive-click="onForgetNode(activeSession.session_id, n.id)">
              <template #trigger>
                <n-button size="tiny" quaternary type="error">Sil</n-button>
              </template>
              Bu düğüm silinsin mi?
            </n-popconfirm>
          </div>
          <pre style="margin: 0; white-space: pre-wrap; word-break: break-word; font-size: 12px">{{ n.content.slice(0, 1500) }}</pre>
        </n-card>
      </template>
    </n-drawer-content>
  </n-drawer>

  <n-modal v-model:show="showAdd" preset="card" title="Memory kaydı ekle" style="width: 480px">
    <n-form label-placement="top">
      <n-form-item label="Oturum (session_id)">
        <n-input v-model:value="nodeForm.session_id" placeholder="ör. project:middle-agentic-..." />
      </n-form-item>
      <n-form-item label="Rol">
        <n-select
          v-model:value="nodeForm.role"
          :options="[
            { label: 'decision (mimari/ürün kararı)', value: 'decision' },
            { label: 'fact (kalıcı proje bilgisi)', value: 'fact' },
            { label: 'note (not / gotcha / TODO)', value: 'note' },
          ]"
        />
      </n-form-item>
      <n-form-item label="İçerik">
        <n-input v-model:value="nodeForm.content" type="textarea" :autosize="{ minRows: 3, maxRows: 8 }" placeholder="Kısa, tek başına anlaşılır bir kayıt yazın…" />
      </n-form-item>
    </n-form>
    <template #footer>
      <n-space justify="end">
        <n-button @click="showAdd = false">İptal</n-button>
        <n-button type="primary" :loading="savingNode" @click="onAddNode">Kaydet</n-button>
      </n-space>
    </template>
  </n-modal>
</template>
