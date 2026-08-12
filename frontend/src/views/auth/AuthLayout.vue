<template>
  <div class="auth-layout">
    <div class="auth-card">
      <div class="auth-logo">
        <el-icon :size="36"><PictureFilled /></el-icon>
        <span>多式联运平台</span>
      </div>
      <p class="auth-subtitle">有色金属多式联运智能决策与调度平台</p>
      <router-view />
    </div>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped lang="scss">
.auth-layout {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: var(--color-bg-dark);
}

.auth-card {
  width: 440px;
  padding: 40px;
  background: var(--color-bg-card);
  border: 1px solid var(--color-border);
  border-radius: 12px;
  animation: fadeInUp 0.5s ease-out;
}

.auth-logo {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  color: var(--color-accent);
  font-size: 26px;
  font-weight: 700;
  letter-spacing: 3px;
  margin-bottom: 8px;
}

.auth-subtitle {
  text-align: center;
  color: var(--color-text-muted);
  font-size: 13px;
  margin-bottom: 32px;
}

@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
