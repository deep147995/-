<template>
  <div class="register-page">
    <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @submit.prevent="handleRegister">
      <el-form-item label="邮箱" prop="email">
        <el-input v-model="form.email" placeholder="请输入邮箱" size="large" />
      </el-form-item>
      <el-form-item label="用户名" prop="username">
        <el-input v-model="form.username" placeholder="请设置用户名（至少3个字符）" size="large" />
      </el-form-item>
      <el-form-item label="密码" prop="password">
        <el-input v-model="form.password" type="password" placeholder="请设置密码（至少6个字符）" show-password size="large" />
      </el-form-item>
      <el-form-item label="确认密码" prop="confirm_password">
        <el-input v-model="form.confirm_password" type="password" placeholder="请再次输入密码" show-password size="large" />
      </el-form-item>
      <el-form-item label="注册角色" prop="role">
        <el-radio-group v-model="form.role" size="large">
          <el-radio-button value="shipper">托运人</el-radio-button>
          <el-radio-button value="carrier">承运人</el-radio-button>
          <el-radio-button value="receiver">收货人</el-radio-button>
        </el-radio-group>
      </el-form-item>
      <el-form-item label="公司名称" prop="company_name">
        <el-input v-model="form.company_name" placeholder="请输入公司名称（选填）" size="large" />
      </el-form-item>
      <el-form-item label="手机号" prop="phone">
        <el-input v-model="form.phone" placeholder="请输入手机号（选填）" size="large" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" size="large" :loading="loading" @click="handleRegister" style="width:100%;">
          {{ loading ? '注册中...' : '注 册' }}
        </el-button>
      </el-form-item>
    </el-form>
    <div class="auth-link">
      已有账号？<router-link to="/login">立即登录</router-link>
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

const form = reactive({
  email: '', username: '', password: '', confirm_password: '',
  role: 'shipper', company_name: '', phone: '',
})

const validateConfirm = (_rule: any, value: string, callback: any) => {
  if (value !== form.password) {
    callback(new Error('两次密码输入不一致'))
  } else {
    callback()
  }
}

const rules = {
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入有效的邮箱地址', trigger: 'blur' },
  ],
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, message: '用户名至少3个字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少6个字符', trigger: 'blur' },
  ],
  confirm_password: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: validateConfirm, trigger: 'blur' },
  ],
}

async function handleRegister() {
  loading.value = true
  try {
    await authStore.register({
      email: form.email,
      username: form.username,
      password: form.password,
      confirm_password: form.confirm_password,
      role: form.role,
      company_name: form.company_name,
      phone: form.phone,
    })
    ElMessage.success('注册成功！请登录')
    router.push('/login')
  } catch (e: any) {
    // 错误已在拦截器处理
  } finally {
    loading.value = false
  }
}
</script>

<style scoped lang="scss">
.register-page { padding: 0; }
.auth-link {
  text-align: center;
  color: var(--color-text-secondary);
  font-size: 14px;
  margin-top: 8px;
  a { color: var(--color-primary); text-decoration: none; font-weight: 500; &:hover { text-decoration: underline; } }
}
</style>
