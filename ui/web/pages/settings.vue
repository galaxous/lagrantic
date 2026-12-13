<script setup lang="ts">
import { NCard, NDescriptions, NDescriptionsItem, NSwitch, NAlert } from 'naive-ui'
import { useGateway } from '~/composables/useGateway'

const { health, isDark, toggleTheme } = useGateway()
</script>

<template>
  <div style="margin-bottom: 20px">
    <h1 style="margin: 0; font-size: 22px">Ayarlar</h1>
    <div style="opacity: 0.65">Bağlantı ve görünüm</div>
  </div>

  <n-card title="Gateway" size="small" style="margin-bottom: 16px">
    <n-descriptions bordered :column="1" label-placement="left">
      <n-descriptions-item label="Servis">{{ health?.service ?? '—' }} (v{{ health?.version ?? '—' }})</n-descriptions-item>
      <n-descriptions-item label="Node">{{ health?.node?.name ?? '—' }} ({{ (health?.node?.roles ?? []).join(', ') }})</n-descriptions-item>
      <n-descriptions-item label="Kimlik doğrulama">{{ health?.auth_required ? 'API anahtarı gerekli' : 'kapalı' }}</n-descriptions-item>
      <n-descriptions-item label="Memory">{{ health?.memory_enabled ? 'açık' : 'kapalı' }}</n-descriptions-item>
    </n-descriptions>
  </n-card>

  <n-card size="small" style="margin-bottom: 16px">
    <div style="display: flex; justify-content: space-between; align-items: center">
      <span>Koyu tema</span>
      <n-switch :value="isDark" @update:value="toggleTheme" />
    </div>
  </n-card>

  <n-alert type="info">
    Gateway adresi ve API anahtarı sunucu tarafında <code>MAGENT_URL</code> / Keychain'den okunur; tarayıcıya gönderilmez.
  </n-alert>
</template>
