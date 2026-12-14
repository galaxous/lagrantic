<script setup lang="ts">
import { h, computed, onMounted, onUnmounted } from 'vue'
import {
  NConfigProvider, NMessageProvider, NLayout, NLayoutHeader, NLayoutSider, NLayoutContent,
  NLayoutFooter, NMenu, NInput, NButton, NIcon, NBadge, NAlert, darkTheme, type GlobalThemeOverrides,
} from 'naive-ui'
import {
  GridOutline, CubeOutline, BarChartOutline, GitNetworkOutline, KeyOutline, ChatbubbleEllipsesOutline, ListOutline, ServerOutline, SettingsOutline,
  SearchOutline, MoonOutline, SunnyOutline, LogOutOutline,
} from '@vicons/ionicons5'
import { useGateway } from '~/composables/useGateway'

const route = useRoute()
const router = useRouter()
const { health, online, authRequired, authenticated, search, isDark, refresh, toggleTheme, login, logout } = useGateway()
const password = ref('')
const loginErr = ref('')

async function onLogin() {
  loginErr.value = ''
  try {
    await login(password.value)
    password.value = ''
  } catch (e: unknown) {
    loginErr.value = e instanceof Error ? e.message : 'Giriş başarısız'
  }
}

const themeOverrides: GlobalThemeOverrides = {
  common: {
    primaryColor: '#1d63ed',
    primaryColorHover: '#1550c4',
    primaryColorPressed: '#1243a8',
    borderRadius: '8px',
  },
}

const icon = (comp: Component) => () => h(NIcon, null, { default: () => h(comp) })

const menuOptions = [
  { label: 'Dashboard', key: '/', icon: icon(GridOutline) },
  { label: 'Modeller', key: '/models', icon: icon(CubeOutline) },
  { label: 'Kullanım', key: '/usage', icon: icon(BarChartOutline) },
  { label: 'Memory', key: '/memory', icon: icon(GitNetworkOutline) },
  { label: 'Anahtarlar', key: '/keys', icon: icon(KeyOutline) },
  { label: 'Sohbet', key: '/chat', icon: icon(ChatbubbleEllipsesOutline) },
  { label: 'Denetim', key: '/audit', icon: icon(ListOutline) },
  { label: 'Yedekler', key: '/backups', icon: icon(ServerOutline) },
  { label: 'Ayarlar', key: '/settings', icon: icon(SettingsOutline) },
]

const readyCount = computed(() => (health.value?.chain ?? []).filter((c) => c.available).length)
const totalCount = computed(() => (health.value?.chain ?? []).length)

let timer: ReturnType<typeof setInterval> | null = null
onMounted(() => {
  refresh()
  timer = setInterval(refresh, 15000)
})
onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>

<template>
  <n-config-provider :theme="isDark ? darkTheme : null" :theme-overrides="themeOverrides">
    <n-message-provider>
      <div v-if="authRequired && !authenticated" style="min-height: 100vh; display: grid; place-items: center; background: #f5f7fa">
        <div style="width: 360px; padding: 28px; background: #fff; border: 1px solid #e3e7ee; border-radius: 12px; box-shadow: 0 2px 10px rgba(16,24,40,.06)">
          <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 16px; font-weight: 600; font-size: 16px">
            <span style="width: 28px; height: 28px; border-radius: 7px; background: #1d63ed; color: #fff; display: grid; place-items: center; font-weight: 700">L</span>
            <span>Lagrantic</span>
          </div>
          <p style="opacity: 0.65; margin: 0 0 16px">Devam etmek için panel parolasını girin.</p>
          <n-input v-model:value="password" type="password" placeholder="Parola" @keyup.enter="onLogin" style="margin-bottom: 12px" />
          <div v-if="loginErr" style="color: #d1332a; margin-bottom: 10px; font-size: 12px">{{ loginErr }}</div>
          <n-button type="primary" block @click="onLogin">Giriş yap</n-button>
        </div>
      </div>

      <n-layout v-else style="height: 100vh">
        <n-layout-header bordered style="height: 52px; display: flex; align-items: center; padding: 0 16px; gap: 16px">
          <div style="display: flex; align-items: center; gap: 10px; width: 196px; font-weight: 600; font-size: 15px">
            <span style="width: 26px; height: 26px; border-radius: 7px; background: #1d63ed; color: #fff; display: grid; place-items: center; font-weight: 700">L</span>
            <span>Lagrantic</span>
          </div>
          <n-input v-model:value="search" placeholder="Ara…" clearable style="max-width: 340px" size="small">
            <template #prefix><n-icon :component="SearchOutline" /></template>
          </n-input>
          <div style="flex: 1" />
          <n-button quaternary circle size="small" @click="toggleTheme" title="Tema">
            <template #icon><n-icon :component="isDark ? SunnyOutline : MoonOutline" /></template>
          </n-button>
          <n-button v-if="authRequired" quaternary circle size="small" @click="logout" title="Çıkış yap">
            <template #icon><n-icon :component="LogOutOutline" /></template>
          </n-button>
        </n-layout-header>

        <n-layout has-sider style="height: calc(100vh - 80px)">
          <n-layout-sider bordered :width="216" content-style="padding: 10px 8px">
            <n-menu
              :value="route.path"
              :options="menuOptions"
              @update:value="(k: string) => router.push(k)"
            />
          </n-layout-sider>

          <n-layout-content content-style="padding: 24px 32px; max-width: 1240px; margin: 0 auto">
            <n-alert v-if="!online && health === null" type="error" title="Gateway'e bağlanılamadı" style="margin-bottom: 20px">
              <code>MAGENT_URL</code> ve API anahtarını kontrol edin (<code>lagrant health</code>).
              <template #action><n-button size="small" @click="refresh">Tekrar dene</n-button></template>
            </n-alert>
            <NuxtPage />
          </n-layout-content>
        </n-layout>

        <n-layout-footer bordered style="height: 28px; display: flex; align-items: center; padding: 0 16px; gap: 18px; font-size: 12px; opacity: 0.8">
          <span style="display: flex; align-items: center; gap: 6px">
            <n-badge dot :type="online ? 'success' : 'error'" />
            {{ online ? 'Gateway çalışıyor' : 'Bağlantı yok' }}
          </span>
          <template v-if="online && health">
            <span>v{{ health.version }}</span>
            <span>{{ health.node?.name }}</span>
            <span>{{ readyCount }}/{{ totalCount }} model hazır</span>
            <span style="flex: 1" />
            <span>{{ health.memory?.nodes ?? 0 }} düğüm</span>
          </template>
        </n-layout-footer>
      </n-layout>
    </n-message-provider>
  </n-config-provider>
</template>
