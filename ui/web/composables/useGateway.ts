import type { HealthResponse } from '~/types/api'
import { apiFetch } from './useApi'

export function useGateway() {
  const health = useState<HealthResponse | null>('gw:health', () => null)
  const online = useState<boolean>('gw:online', () => false)
  const loading = useState<boolean>('gw:loading', () => false)
  const authRequired = useState<boolean>('gw:authReq', () => false)
  const authenticated = useState<boolean>('gw:authed', () => true)
  const search = useState<string>('ui:search', () => '')
  const isDark = useState<boolean>('ui:dark', () =>
    typeof localStorage !== 'undefined' ? localStorage.getItem('theme') === 'dark' : false,
  )

  async function checkAuth() {
    try {
      const r = await fetch('/auth/me')
      if (r.ok) {
        const d = (await r.json()) as { auth_required: boolean; authenticated: boolean }
        authRequired.value = d.auth_required
        authenticated.value = d.authenticated
      }
    } catch {}
  }

  async function login(password: string) {
    const r = await fetch('/auth/login', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ password }),
    })
    if (!r.ok) throw new Error('Geçersiz parola')
    authenticated.value = true
    await refresh()
  }

  async function logout() {
    await fetch('/auth/logout', { method: 'POST' })
    authenticated.value = false
    health.value = null
  }

  async function refresh() {
    await checkAuth()
    if (authRequired.value && !authenticated.value) return
    loading.value = true
    try {
      health.value = await apiFetch<HealthResponse>('health')
      online.value = true
    } catch {
      online.value = false
    } finally {
      loading.value = false
    }
  }

  function toggleTheme() {
    isDark.value = !isDark.value
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem('theme', isDark.value ? 'dark' : 'light')
    }
  }

  return { health, online, loading, authRequired, authenticated, search, isDark, refresh, toggleTheme, login, logout }
}
