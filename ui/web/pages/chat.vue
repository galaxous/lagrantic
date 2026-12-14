<script setup lang="ts">
import { computed } from 'vue'
import { NCard, NSelect, NInput, NButton, NSpace, NTag, NAlert } from 'naive-ui'
import { useGateway } from '~/composables/useGateway'
import { useChat } from '~/composables/useChat'

const { health } = useGateway()
const { messages, sending, error, send, clear } = useChat()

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
  <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px">
    <div>
      <h1 style="margin: 0; font-size: 22px">Sohbet</h1>
      <div style="opacity: 0.65">Gateway üzerinden doğrudan model testi</div>
    </div>
    <n-space>
      <n-select v-model:value="selectedModel" :options="modelOptions" placeholder="Otomatik (zincir)" style="width: 260px" />
      <n-button @click="clear">Temizle</n-button>
    </n-space>
  </div>

  <n-card style="margin-bottom: 14px; min-height: 360px; max-height: 55vh; overflow: auto">
    <div v-if="!messages.length" style="opacity: 0.5; text-align: center; padding: 80px 0">
      Test etmek için aşağıya bir mesaj yazın.
    </div>
    <div v-for="(m, i) in messages" :key="i" style="margin-bottom: 14px">
      <div style="font-size: 11px; font-weight: 600; text-transform: uppercase; opacity: 0.6; margin-bottom: 4px">
        {{ m.role }}
        <n-tag v-if="m.model" size="tiny" bordered={false} style="margin-left: 6px">{{ m.model }}</n-tag>
      </div>
      <pre style="margin: 0; white-space: pre-wrap; word-break: break-word; font-family: inherit">{{ m.content }}</pre>
    </div>
  </n-card>

  <n-alert v-if="error" type="error" style="margin-bottom: 12px">{{ error }}</n-alert>

  <div style="display: flex; gap: 10px">
    <n-input v-model:value="input" placeholder="Mesaj yazın…" :disabled="sending" @keyup.enter="onSend" />
    <n-button type="primary" :loading="sending" @click="onSend">Gönder</n-button>
  </div>
</template>
