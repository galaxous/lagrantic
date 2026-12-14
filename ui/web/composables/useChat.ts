import { computed, watch } from 'vue'
import { apiFetch } from './useApi'

export interface ChatMessage {
  role: 'user' | 'assistant' | 'system'
  content: string
  model?: string
}

export interface ChatThread {
  id: string
  title: string
  retain: boolean
  messages: ChatMessage[]
  updatedAt: number
}

const STORAGE_KEY = 'lagrantic:chats:v1'

function uid() {
  return 'ui-' + Math.random().toString(36).slice(2, 10)
}

export function useChat() {
  const chats = ref<ChatThread[]>([])
  const activeId = ref<string>('')
  const sending = ref(false)
  const error = ref<string | null>(null)

  if (typeof localStorage !== 'undefined') {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]') as ChatThread[]
      if (Array.isArray(saved) && saved.length) {
        chats.value = saved
        activeId.value = saved[0].id
      }
    } catch {}
  }

  if (!chats.value.length) {
    const first: ChatThread = { id: uid(), title: 'Yeni sohbet', retain: false, messages: [], updatedAt: Date.now() }
    chats.value = [first]
    activeId.value = first.id
  }

  watch(
    chats,
    (v) => {
      if (typeof localStorage !== 'undefined') {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(v))
      }
    },
    { deep: true },
  )

  const activeChat = computed(() => chats.value.find((c) => c.id === activeId.value) ?? chats.value[0])
  const messages = computed(() => activeChat.value?.messages ?? [])

  function newChat() {
    const c: ChatThread = { id: uid(), title: 'Yeni sohbet', retain: false, messages: [], updatedAt: Date.now() }
    chats.value.unshift(c)
    activeId.value = c.id
    error.value = null
  }

  function selectChat(id: string) {
    activeId.value = id
    error.value = null
  }

  function deleteChat(id: string) {
    chats.value = chats.value.filter((c) => c.id !== id)
    if (!chats.value.length) newChat()
    else if (activeId.value === id) activeId.value = chats.value[0].id
  }

  async function persistMessage(sessionId: string, role: string, content: string) {
    await apiFetch('v1/memory/events', {
      method: 'POST',
      body: { session_id: sessionId, role, content },
    }).catch(() => {})
  }

  async function toggleRetain(val: boolean) {
    const chat = activeChat.value
    if (!chat) return
    chat.retain = val
    if (val && chat.messages.length) {
      for (const m of chat.messages) {
        await persistMessage(chat.id, m.role, m.content)
      }
    }
  }

  async function send(prompt: string, model?: string) {
    const text = prompt.trim()
    const chat = activeChat.value
    if (!text || !chat) return
    if (!chat.messages.length) chat.title = text.slice(0, 36)
    chat.messages.push({ role: 'user', content: text })
    chat.updatedAt = Date.now()
    if (chat.retain) await persistMessage(chat.id, 'user', text)

    sending.value = true
    error.value = null
    try {
      const payload = {
        ...(model ? { model } : {}),
        messages: chat.messages.map((m) => ({ role: m.role, content: m.content })),
      }
      const res = await apiFetch<{
        model?: string
        choices?: Array<{ message?: { content?: string } }>
      }>('v1/chat/completions', { method: 'POST', body: payload })
      const reply = res.choices?.[0]?.message?.content ?? ''
      chat.messages.push({ role: 'assistant', content: reply, model: res.model })
      chat.updatedAt = Date.now()
      if (chat.retain && reply) await persistMessage(chat.id, 'assistant', reply)
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      sending.value = false
    }
  }

  function clear() {
    if (activeChat.value) {
      activeChat.value.messages = []
      activeChat.value.title = 'Yeni sohbet'
    }
    error.value = null
  }

  return { chats, activeChat, activeId, messages, sending, error, newChat, selectChat, deleteChat, toggleRetain, send, clear }
}
