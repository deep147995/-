<template>
  <div class="auth-layout">
    <div class="auth-card">
      <div class="auth-logo">
        <el-icon :size="36" color="#1A73E8"><Ship /></el-icon>
        <span>多式联运查询平台</span>
      </div>
      <p class="auth-subtitle">湖南省多式联运路径智能查询与比价平台</p>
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
  background: linear-gradient(135deg, #F5F7FA 0%, #E8F0FE 100%);
}

.auth-card {
  width: 440px;
  padding: 40px;
  background: #FFFFFF;
  border: 1px solid var(--color-border-light);
  border-radius: 16px;
  box-shadow: 0 4px 24px rgba(0,0,0,0.06);
  animation: fadeInUp 0.5s ease-out;
}

.auth-logo {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  color: var(--color-primary);
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 8px;
}

.auth-subtitle {
  text-align: center;
  color: var(--color-text-secondary);
  font-size: 13px;
  margin-bottom: 32px;
}

@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
