<script setup lang="ts">
import { computed, nextTick, onMounted, watch } from 'vue'
import { NCard, NSelect, NInput, NButton, NSpace, NTag, NAlert, NSwitch, NList, NListItem, useMessage } from 'naive-ui'
import { useGateway } from '~/composables/useGateway'
import { useChat } from '~/composables/useChat'
import { useI18n } from '~/composables/useI18n'
import { renderMarkdown } from '~/utils/markdown'

const route = useRoute()
const msg = useMessage()
const { t } = useI18n()
const { health } = useGateway()
const {
  chats, activeChat, activeId, messages, sending, attaching, error, gatewaySessions,
  loadGatewaySessions, attachSession, newChat, selectChat, deleteChat, toggleRetain, send, stop, clear,
} = useChat()

const selectedModel = ref<string | null>(null)
const selectedGatewaySession = ref<string | null>(null)
const input = ref('')
const scrollBox = ref<HTMLElement | null>(null)

const modelOptions = computed(() => [
  { label: t('chat_auto_model'), value: '' },
  ...(health.value?.chain ?? []).map((c) => ({ label: `${c.name} (${c.model})`, value: c.name })),
])

const sessionOptions = computed(() =>
  gatewaySessions.value.map((s) => ({
    label: `${s.session_id} (${s.nodes})`,
    value: s.session_id,
  })),
)

onMounted(async () => {
  await loadGatewaySessions()
  const qSession = typeof route.query.session === 'string' ? route.query.session.trim() : ''
  if (qSession) {
    await attachSession(qSession)
  }
})

watch(
  () => messages.value.map((m) => m.content.length).join(','),
  async () => {
    await nextTick()
    if (scrollBox.value) scrollBox.value.scrollTop = scrollBox.value.scrollHeight
  },
)

async function onAttach(val: string | null) {
  if (!val) return
  await attachSession(val)
  selectedGatewaySession.value = null
}

async function onSend() {
  const text = input.value
  if (!text.trim() || sending.value) return
  input.value = ''
  await send(text, selectedModel.value || undefined)
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    onSend()
  }
}

async function onMarkdownClick(e: MouseEvent) {
  const target = e.target as HTMLElement | null
  if (!target?.dataset?.copyCode) return
  const pre = target.closest('.md-code-wrap')?.querySelector('pre code')
  if (!pre?.textContent) return
  try {
    await navigator.clipboard.writeText(pre.textContent)
    msg.success(t('chat_copied'))
  } catch {
    msg.error(t('chat_copy_failed'))
  }
}
</script>

<template>
  <div style="display: grid; grid-template-columns: 245px 1fr; gap: 16px; align-items: start">
    <n-card size="small" :title="t('chat_threads')" content-style="padding: 8px">
      <template #header-extra>
        <n-button size="tiny" type="primary" @click="newChat">{{ t('chat_new') }}</n-button>
      </template>
      <div style="margin-bottom: 8px">
        <n-select
          v-model:value="selectedGatewaySession"
          :options="sessionOptions"
          :loading="attaching"
          :placeholder="t('chat_attach_session')"
          filterable
          clearable
          size="small"
          @update:value="onAttach"
        />
      </div>
      <n-list hoverable clickable :show-divider="false">
        <n-list-item
          v-for="c in chats"
          :key="c.id"
          :style="c.id === activeId ? 'background: rgba(29, 99, 237, 0.1); border-radius: 6px' : 'border-radius: 6px'"
          @click="selectChat(c.id)"
        >
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px">
            <span style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12.5px">
              <n-tag v-if="c.attached" size="tiny" type="info" :bordered="false" style="margin-right: 4px">DB</n-tag>
              {{ c.title }}
            </span>
            <n-button size="tiny" quaternary @click.stop="deleteChat(c.id)">×</n-button>
          </div>
        </n-list-item>
      </n-list>
    </n-card>

    <div>
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; flex-wrap: wrap; gap: 10px">
        <div>
          <h1 style="margin: 0; font-size: 22px; display: flex; align-items: center; gap: 8px">
            <span>{{ t('chat_title') }}</span>
            <n-tag v-if="activeChat?.attached" size="small" type="info" :bordered="false">{{ activeChat.id }}</n-tag>
          </h1>
          <div style="opacity: 0.65">{{ t('chat_sub') }}</div>
        </div>
        <n-space align="center">
          <span style="font-size: 12.5px; opacity: 0.8">{{ t('chat_retain') }}</span>
          <n-switch :value="activeChat?.retain" size="small" @update:value="toggleRetain" />
          <n-select v-model:value="selectedModel" :options="modelOptions" :placeholder="t('chat_auto_model')" style="width: 220px" />
          <n-button v-if="activeChat?.attached" size="small" @click="attachSession(activeChat.id)">{{ t('refresh') }}</n-button>
          <n-button size="small" @click="clear">{{ t('chat_clear') }}</n-button>
        </n-space>
      </div>

      <n-card style="margin-bottom: 14px" content-style="padding: 0">
        <div ref="scrollBox" style="min-height: 360px; max-height: 55vh; overflow: auto; padding: 16px" @click="onMarkdownClick">
          <div v-if="!messages.length" style="opacity: 0.5; text-align: center; padding: 80px 0">
            {{ t('chat_empty') }}
          </div>
          <div v-for="(m, i) in messages" :key="i" style="margin-bottom: 16px">
            <div style="font-size: 11px; font-weight: 600; text-transform: uppercase; opacity: 0.6; margin-bottom: 4px">
              {{ m.role }}
              <n-tag v-if="m.model" size="tiny" :bordered="false" style="margin-left: 6px">{{ m.model }}</n-tag>
            </div>
            <div v-if="m.role === 'assistant'" class="md-body" v-html="renderMarkdown(m.content || (sending && i === messages.length - 1 ? '…' : ''))" />
            <pre v-else style="margin: 0; white-space: pre-wrap; word-break: break-word; font-family: inherit">{{ m.content }}</pre>
          </div>
        </div>
      </n-card>

      <n-alert v-if="error" type="error" style="margin-bottom: 12px">{{ error }}</n-alert>

      <div style="display: flex; gap: 10px; align-items: flex-end">
        <n-input
          v-model:value="input"
          type="textarea"
          :autosize="{ minRows: 1, maxRows: 5 }"
          :placeholder="t('chat_placeholder')"
          :disabled="sending"
          @keydown="onKeydown"
        />
        <n-button v-if="sending" type="error" secondary @click="stop">{{ t('chat_stop') }}</n-button>
        <n-button v-else type="primary" @click="onSend">{{ t('chat_send') }}</n-button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.md-body :deep(.md-p) {
  margin: 0 0 6px;
  line-height: 1.55;
}
.md-body :deep(.md-gap) {
  height: 6px;
}
.md-body :deep(.md-h) {
  margin: 10px 0 6px;
  font-weight: 600;
}
.md-body :deep(.md-list) {
  margin: 4px 0 8px;
  padding-left: 20px;
}
.md-body :deep(.md-quote) {
  margin: 6px 0;
  padding: 4px 10px;
  border-left: 3px solid #1d63ed;
  opacity: 0.85;
}
.md-body :deep(.md-inline-code) {
  padding: 1px 5px;
  border-radius: 4px;
  background: rgba(128, 128, 128, 0.16);
  font-size: 12px;
}
.md-body :deep(.md-code-wrap) {
  margin: 8px 0;
  border: 1px solid rgba(128, 128, 128, 0.25);
  border-radius: 8px;
  overflow: hidden;
}
.md-body :deep(.md-code-bar) {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 10px;
  font-size: 11px;
  background: rgba(128, 128, 128, 0.12);
}
.md-body :deep(.md-copy-btn) {
  border: 1px solid rgba(128, 128, 128, 0.35);
  background: transparent;
  color: inherit;
  border-radius: 4px;
  padding: 1px 8px;
  font-size: 11px;
  cursor: pointer;
}
.md-body :deep(.md-pre) {
  margin: 0;
  padding: 10px 12px;
  overflow-x: auto;
  font-size: 12px;
  line-height: 1.45;
}
</style>
