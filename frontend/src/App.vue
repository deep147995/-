<template>
  <div v-if="initializing" class="app-loading">
    <div class="loading-spinner">
      <el-icon :size="48" class="is-loading"><Loading /></el-icon>
      <p style="color:var(--color-text-muted);margin-top:16px;">正在加载...</p>
    </div>
  </div>
  <router-view v-else />
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
const initializing = ref(true)

onMounted(async () => {
  if (authStore.isAuthenticated) {
    await authStore.fetchUser()
  }
  initializing.value = false
})
</script>

<style scoped>
.app-loading {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  background: var(--color-bg-dark);
}
.loading-spinner {
  text-align: center;
}
.is-loading {
  animation: rotating 1.2s linear infinite;
  color: var(--color-accent);
}
@keyframes rotating {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
</style>
