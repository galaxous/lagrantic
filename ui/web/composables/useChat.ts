import { apiFetch } from './useApi'

export interface ChatMessage {
  role: 'user' | 'assistant' | 'system'
  content: string
  model?: string
}

export function useChat() {
  const messages = ref<ChatMessage[]>([])
  const sending = ref(false)
  const error = ref<string | null>(null)

  async function send(prompt: string, model?: string) {
    const text = prompt.trim()
    if (!text) return
    messages.value.push({ role: 'user', content: text })
    sending.value = true
    error.value = null
    try {
      const payload = {
        ...(model ? { model } : {}),
        messages: messages.value.map((m) => ({ role: m.role, content: m.content })),
      }
      const res = await apiFetch<{
        model?: string
        choices?: Array<{ message?: { content?: string } }>
      }>('v1/chat/completions', { method: 'POST', body: payload })
      const reply = res.choices?.[0]?.message?.content ?? ''
      messages.value.push({ role: 'assistant', content: reply, model: res.model })
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      sending.value = false
    }
  }

  function clear() {
    messages.value = []
    error.value = null
  }

  return { messages, sending, error, send, clear }
}
