<template>
  <div class="login-page">
    <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @submit.prevent="handleLogin">
      <el-form-item label="用户名" prop="username">
        <el-input v-model="form.username" placeholder="请输入用户名" size="large" />
      </el-form-item>
      <el-form-item label="密码" prop="password">
        <el-input v-model="form.password" type="password" placeholder="请输入密码" show-password size="large" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" size="large" :loading="loading" @click="handleLogin" style="width:100%;">
          {{ loading ? '登录中...' : '登 录' }}
        </el-button>
      </el-form-item>
    </el-form>
    <div class="auth-link">
      还没有账号？<router-link to="/register">立即注册</router-link>
    </div>
    <div class="preset-accounts">
      <p class="preset-title">预置演示账号</p>
      <div class="account-grid">
        <span class="account-item">管理员：admin / admin123</span>
        <span class="account-item">托运人：shipper / shipper123</span>
        <span class="account-item">承运人：carrier / carrier123</span>
        <span class="account-item">收货人：receiver / receiver123</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()
const loading = ref(false)

const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function handleLogin() {
  loading.value = true
  try {
    await authStore.login({ username: form.username, password: form.password })
    ElMessage.success('登录成功')
    router.push('/home')
  } catch (e: any) {
    // 错误已在拦截器处理
  } finally {
    loading.value = false
  }
}
</script>

<style scoped lang="scss">
.login-page { padding: 0; }
.auth-link {
  text-align: center;
  color: var(--color-text-secondary);
  font-size: 14px;
  margin-top: 8px;
  a { color: var(--color-primary); text-decoration: none; font-weight: 500; &:hover { text-decoration: underline; } }
}

.preset-accounts {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--color-border-light);
  .preset-title {
    font-size: 12px;
    color: var(--color-text-muted);
    margin-bottom: 8px;
    text-align: center;
  }
  .account-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 4px 12px;
    .account-item {
      font-size: 11px;
      color: var(--color-text-muted);
      font-family: monospace;
    }
  }
}
</style>
