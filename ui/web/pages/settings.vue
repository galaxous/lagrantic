<script setup lang="ts">
import { NCard, NDescriptions, NDescriptionsItem, NSwitch, NAlert, NRadioGroup, NRadioButton } from 'naive-ui'
import { useGateway } from '~/composables/useGateway'
import { useI18n, type Lang } from '~/composables/useI18n'

const { health, isDark, toggleTheme } = useGateway()
const { lang, setLang, t } = useI18n()
</script>

<template>
  <div style="margin-bottom: 20px">
    <h1 style="margin: 0; font-size: 22px">{{ t('settings_title') }}</h1>
    <div style="opacity: 0.65">{{ t('settings_sub') }}</div>
  </div>

  <n-card title="Gateway" size="small" style="margin-bottom: 16px">
    <n-descriptions bordered :column="1" label-placement="left">
      <n-descriptions-item :label="t('settings_service')">{{ health?.service ?? '—' }} (v{{ health?.version ?? '—' }})</n-descriptions-item>
      <n-descriptions-item :label="t('settings_node')">{{ health?.node?.name ?? '—' }} ({{ (health?.node?.roles ?? []).join(', ') }})</n-descriptions-item>
      <n-descriptions-item :label="t('settings_auth')">{{ health?.auth_required ? t('settings_auth_req') : t('settings_auth_off') }}</n-descriptions-item>
      <n-descriptions-item label="Memory">{{ health?.memory_enabled ? t('settings_on') : t('settings_auth_off') }}</n-descriptions-item>
    </n-descriptions>
  </n-card>

  <n-card size="small" style="margin-bottom: 16px">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px">
      <span>{{ t('settings_dark') }}</span>
      <n-switch :value="isDark" @update:value="toggleTheme" />
    </div>
    <div style="display: flex; justify-content: space-between; align-items: center">
      <span>{{ t('settings_language') }}</span>
      <n-radio-group :value="lang" size="small" @update:value="(v: Lang) => setLang(v)">
        <n-radio-button value="en">English</n-radio-button>
        <n-radio-button value="tr">Türkçe</n-radio-button>
      </n-radio-group>
    </div>
  </n-card>

  <n-alert type="info">
    {{ t('settings_env_note') }}
  </n-alert>
</template>
