<script setup lang="ts">
import { computed } from 'vue'
import { NCard, NSelect, NInput, NButton, NSpace, NTag, NAlert, NSwitch, NList, NListItem } from 'naive-ui'
import { useGateway } from '~/composables/useGateway'
import { useChat } from '~/composables/useChat'

const { health } = useGateway()
const { chats, activeChat, activeId, messages, sending, error, newChat, selectChat, deleteChat, toggleRetain, send, clear } = useChat()

const selectedModel = ref<string | null>(null)
const input = ref('')

const modelOptions = computed(() => [
  { label: 'Otomatik (zincir)', value: '' },
  ...(health.value?.chain ?? []).map((c) => ({ label: `${c.name} (${c.model})`, value: c.name })),
])

async function onSend() {
  const text = input.value
  if (!text.trim() || sending.value) return
  input.value = ''
  await send(text, selectedModel.value || undefined)
}
</script>

<template>
  <div style="display: grid; grid-template-columns: 230px 1fr; gap: 16px; align-items: start">
    <n-card size="small" title="Sohbetler" content-style="padding: 8px">
      <template #header-extra>
        <n-button size="tiny" type="primary" @click="newChat">Yeni</n-button>
      </template>
      <n-list hoverable clickable :show-divider="false">
        <n-list-item
          v-for="c in chats"
          :key="c.id"
          :style="c.id === activeId ? 'background: rgba(29, 99, 237, 0.1); border-radius: 6px' : 'border-radius: 6px'"
          @click="selectChat(c.id)"
        >
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px">
            <span style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12.5px">{{ c.title }}</span>
            <n-button size="tiny" quaternary @click.stop="deleteChat(c.id)">×</n-button>
          </div>
        </n-list-item>
      </n-list>
    </n-card>

    <div>
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; flex-wrap: wrap; gap: 10px">
        <div>
          <h1 style="margin: 0; font-size: 22px">Sohbet</h1>
          <div style="opacity: 0.65">Varsayılan: tarayıcıda saklanır</div>
        </div>
        <n-space align="center">
          <span style="font-size: 12.5px; opacity: 0.8">DB'de sakla</span>
          <n-switch :value="activeChat?.retain" size="small" @update:value="toggleRetain" />
          <n-select v-model:value="selectedModel" :options="modelOptions" placeholder="Otomatik (zincir)" style="width: 220px" />
          <n-button size="small" @click="clear">Temizle</n-button>
        </n-space>
      </div>

      <n-card style="margin-bottom: 14px; min-height: 360px; max-height: 55vh; overflow: auto">
        <div v-if="!messages.length" style="opacity: 0.5; text-align: center; padding: 80px 0">
          Test etmek için aşağıya bir mesaj yazın.
        </div>
        <div v-for="(m, i) in messages" :key="i" style="margin-bottom: 14px">
          <div style="font-size: 11px; font-weight: 600; text-transform: uppercase; opacity: 0.6; margin-bottom: 4px">
            {{ m.role }}
            <n-tag v-if="m.model" size="tiny" :bordered="false" style="margin-left: 6px">{{ m.model }}</n-tag>
          </div>
          <pre style="margin: 0; white-space: pre-wrap; word-break: break-word; font-family: inherit">{{ m.content }}</pre>
        </div>
      </n-card>

      <n-alert v-if="error" type="error" style="margin-bottom: 12px">{{ error }}</n-alert>

      <div style="display: flex; gap: 10px">
        <n-input v-model:value="input" placeholder="Mesaj yazın…" :disabled="sending" @keyup.enter="onSend" />
        <n-button type="primary" :loading="sending" @click="onSend">Gönder</n-button>
      </div>
    </div>
  </div>
</template>
