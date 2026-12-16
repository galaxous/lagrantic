import { computed, watch } from 'vue'
import type { MemorySession, SessionGraph } from '~/types/api'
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
  attached?: boolean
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
  const gatewaySessions = ref<MemorySession[]>([])
  const attaching = ref(false)
  let abortCtrl: AbortController | null = null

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

  async function loadGatewaySessions() {
    try {
      const res = await apiFetch<{ sessions: MemorySession[] }>('v1/memory/sessions?limit=50')
      gatewaySessions.value = res.sessions ?? []
    } catch {}
  }

  async function attachSession(sessionId: string) {
    const sid = sessionId.trim()
    if (!sid) return
    stop()
    attaching.value = true
    error.value = null
    try {
      const graph = await apiFetch<SessionGraph>(`v1/memory/sessions/${encodeURIComponent(sid)}?limit=100`)
      const loaded: ChatMessage[] = [...(graph.nodes ?? [])]
        .sort((a, b) => a.created_at - b.created_at)
        .map((n) => ({
          role: n.role === 'user' ? 'user' : n.role === 'assistant' ? 'assistant' : 'system',
          content: n.role === 'user' || n.role === 'assistant' ? n.content : `[${n.role}] ${n.content}`,
        }))
      const existing = chats.value.find((c) => c.id === sid)
      if (existing) {
        existing.messages = loaded
        existing.retain = true
        existing.attached = true
        existing.updatedAt = Date.now()
        activeId.value = existing.id
      } else {
        const thread: ChatThread = {
          id: sid,
          title: sid,
          retain: true,
          attached: true,
          messages: loaded,
          updatedAt: Date.now(),
        }
        chats.value.unshift(thread)
        activeId.value = thread.id
      }
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      attaching.value = false
    }
  }

  function newChat() {
    stop()
    const c: ChatThread = { id: uid(), title: 'Yeni sohbet', retain: false, messages: [], updatedAt: Date.now() }
    chats.value.unshift(c)
    activeId.value = c.id
    error.value = null
  }

  function selectChat(id: string) {
    stop()
    activeId.value = id
    error.value = null
  }

  function deleteChat(id: string) {
    if (activeId.value === id) stop()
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

  function stop() {
    if (abortCtrl) {
      abortCtrl.abort()
      abortCtrl = null
    }
  }

  async function send(prompt: string, model?: string) {
    const text = prompt.trim()
    const chat = activeChat.value
    if (!text || !chat) return
    if (!chat.messages.length && !chat.attached) chat.title = text.slice(0, 36)
    chat.messages.push({ role: 'user', content: text })
    chat.updatedAt = Date.now()

    const payload = {
      ...(model ? { model } : {}),
      stream: true,
      messages: chat.messages
        .filter((m) => m.role === 'user' || m.role === 'assistant')
        .map((m) => ({ role: m.role, content: m.content })),
    }

    const assistantMsg: ChatMessage = reactive({ role: 'assistant', content: '', model: undefined })
    chat.messages.push(assistantMsg)

    sending.value = true
    error.value = null
    abortCtrl = new AbortController()
    try {
      const res = await fetch('/api/v1/chat/completions', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'x-session-id': chat.id,
          'x-memory': chat.retain ? 'on' : 'off',
        },
        body: JSON.stringify(payload),
        signal: abortCtrl.signal,
      })

      if (!res.ok) {
        const raw = await res.text()
        let msg = raw
        try {
          const j = JSON.parse(raw)
          msg = j.detail || j.error?.message || raw
        } catch {}
        throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg))
      }

      const tierHeader = res.headers.get('x-gateway-tier-name') || res.headers.get('x-gateway-model') || undefined
      if (tierHeader) assistantMsg.model = tierHeader

      const ct = res.headers.get('content-type') || ''
      if (!ct.includes('text/event-stream') || !res.body) {
        const data = (await res.json()) as {
          model?: string
          choices?: Array<{ message?: { content?: string } }>
        }
        assistantMsg.content = data.choices?.[0]?.message?.content ?? ''
        if (!assistantMsg.model && data.model) assistantMsg.model = data.model
      } else {
        const reader = res.body.getReader()
        const decoder = new TextDecoder()
        let buf = ''
        while (true) {
          const { done, value } = await reader.read()
          if (done) break
          buf += decoder.decode(value, { stream: true })
          const lines = buf.split('\n')
          buf = lines.pop() ?? ''
          for (const rawLine of lines) {
            const line = rawLine.trim()
            if (!line.startsWith('data:')) continue
            const dataStr = line.slice(5).trim()
            if (!dataStr || dataStr === '[DONE]') continue
            try {
              const chunk = JSON.parse(dataStr) as {
                model?: string
                choices?: Array<{ delta?: { content?: string }; message?: { content?: string } }>
              }
              if (!assistantMsg.model && chunk.model) assistantMsg.model = chunk.model
              const delta = chunk.choices?.[0]?.delta?.content ?? chunk.choices?.[0]?.message?.content ?? ''
              if (delta) assistantMsg.content += delta
            } catch {}
          }
        }
      }
      chat.updatedAt = Date.now()
    } catch (e: unknown) {
      if (e instanceof DOMException && e.name === 'AbortError') {
        if (!assistantMsg.content) chat.messages.pop()
      } else {
        if (!assistantMsg.content) chat.messages.pop()
        error.value = e instanceof Error ? e.message : String(e)
      }
    } finally {
      abortCtrl = null
      sending.value = false
    }
  }

  function clear() {
    stop()
    if (activeChat.value) {
      activeChat.value.messages = []
      if (!activeChat.value.attached) activeChat.value.title = 'Yeni sohbet'
    }
    error.value = null
  }

  return {
    chats,
    activeChat,
    activeId,
    messages,
    sending,
    attaching,
    error,
    gatewaySessions,
    loadGatewaySessions,
    attachSession,
    newChat,
    selectChat,
    deleteChat,
    toggleRetain,
    send,
    stop,
    clear,
  }
}
