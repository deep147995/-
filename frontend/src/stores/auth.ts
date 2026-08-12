/** 认证状态管理 (Pinia) */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { authApi } from '@/api'
import type { User, LoginRequest, RegisterRequest } from '@/types'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string>(localStorage.getItem('token') || '')
  const user = ref<User | null>(null)
  const loading = ref(false)

  const isAuthenticated = computed(() => !!token.value)

  // 尝试从 localStorage 恢复 user
  try {
    const saved = localStorage.getItem('user')
    if (saved) user.value = JSON.parse(saved)
  } catch { /* ignore */ }

  async function login(credentials: LoginRequest) {
    loading.value = true
    try {
      const res: any = await authApi.login(credentials)
      token.value = res.access_token
      user.value = res.user
      localStorage.setItem('token', res.access_token)
      localStorage.setItem('user', JSON.stringify(res.user))
      return res
    } finally {
      loading.value = false
    }
  }

  async function register(data: RegisterRequest) {
    loading.value = true
    try {
      const res: any = await authApi.register(data)
      return res
    } finally {
      loading.value = false
    }
  }

  async function fetchUser() {
    if (!token.value) return
    try {
      const res: any = await authApi.me()
      user.value = res as User
      localStorage.setItem('user', JSON.stringify(res))
    } catch {
      // token 失效，清除
      logout(false)
    }
  }

  function logout(redirect = true) {
    token.value = ''
    user.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    if (redirect) {
      window.location.href = '/login'
    }
  }

  return { token, user, loading, isAuthenticated, login, register, fetchUser, logout }
})
