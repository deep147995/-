<template>
  <div class="app-layout">
    <!-- 侧边栏 -->
    <aside class="sidebar">
      <div class="sidebar-logo">
        <el-icon :size="24" color="var(--color-primary)"><Ship /></el-icon>
        <span class="logo-text">多式联运查询平台</span>
      </div>

      <el-menu :default-active="activeMenu" router background-color="transparent"
               text-color="var(--color-text-secondary)" active-text-color="var(--color-primary)">
        <!-- 首页 -->
        <el-menu-item index="/home">
          <el-icon><HomeFilled /></el-icon>
          <span>首页</span>
        </el-menu-item>

        <!-- 托运人菜单 -->
        <template v-if="isShipper || isAdmin">
          <el-menu-item index="/routes/results">
            <el-icon><Search /></el-icon>
            <span>路径查询</span>
          </el-menu-item>
          <el-menu-item index="/inquiries">
            <el-icon><Document /></el-icon>
            <span>我的询价</span>
          </el-menu-item>
        </template>

        <!-- 承运人菜单 -->
        <template v-if="isCarrier || isAdmin">
          <el-menu-item index="/quote-hall">
            <el-icon><List /></el-icon>
            <span>询价大厅</span>
          </el-menu-item>
          <el-menu-item index="/quotes">
            <el-icon><Tickets /></el-icon>
            <span>我的报价</span>
          </el-menu-item>
        </template>

        <!-- 运输订单 (所有角色) -->
        <template v-if="isAuthenticated">
          <el-menu-item index="/shipments">
            <el-icon><Van /></el-icon>
            <span>运输订单</span>
          </el-menu-item>
        </template>

        <!-- 支付结算 (托运人) -->
        <template v-if="isShipper || isAdmin">
          <el-menu-item index="/payments">
            <el-icon><Wallet /></el-icon>
            <span>支付结算</span>
          </el-menu-item>
        </template>

        <!-- 数据分析 (托运人/管理员) -->
        <template v-if="isShipper || isAdmin">
          <el-menu-item index="/analytics">
            <el-icon><DataAnalysis /></el-icon>
            <span>数据分析</span>
          </el-menu-item>
        </template>

        <!-- 需求预测 -->
        <el-menu-item index="/predictions">
          <el-icon><TrendCharts /></el-icon>
          <span>需求预测</span>
        </el-menu-item>

        <!-- 报告导出 (托运人/管理员) -->
        <template v-if="isShipper || isAdmin">
          <el-menu-item index="/reports">
            <el-icon><DocumentCopy /></el-icon>
            <span>报告导出</span>
          </el-menu-item>
        </template>

        <!-- 订单审核 (管理员) -->
        <template v-if="isAdmin">
          <el-menu-item index="/approvals">
            <el-icon><Checked /></el-icon>
            <span>订单审核</span>
            <el-badge v-if="pendingApprovalCount > 0" :value="pendingApprovalCount" class="menu-badge" />
          </el-menu-item>
        </template>

        <!-- 知识库 -->
        <el-sub-menu index="knowledge">
          <template #title>
            <el-icon><Reading /></el-icon>
            <span>知识库</span>
          </template>
          <el-menu-item index="/nodes-ref">节点速查</el-menu-item>
          <el-menu-item index="/rates">费率标准</el-menu-item>
          <el-menu-item index="/policy">政策信息</el-menu-item>
        </el-sub-menu>
      </el-menu>

      <div class="sidebar-footer">
        <span>v2.0 | 湖南多式联运</span>
      </div>
    </aside>

    <!-- 主内容区 -->
    <div class="main-area">
      <header class="top-bar">
        <div class="breadcrumb-area">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/home' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item v-if="pageTitle">{{ pageTitle }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="top-actions">
          <el-dropdown v-if="authStore.user" trigger="click">
            <span class="user-info">
              <el-avatar :size="32" icon="UserFilled" />
              <span class="username">{{ authStore.user.username }}</span>
              <el-tag size="small" :type="roleTagType" effect="light" round>
                {{ roleLabel }}
              </el-tag>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item disabled>
                  <div style="color: var(--color-text-secondary); font-size: 13px;">
                    {{ authStore.user.email }}
                  </div>
                </el-dropdown-item>
                <el-dropdown-item v-if="authStore.user.company_name" disabled>
                  <div style="color: var(--color-text-secondary); font-size: 12px;">
                    {{ authStore.user.company_name }}
                  </div>
                </el-dropdown-item>
                <el-dropdown-item divided @click="handleLogout">
                  <el-icon><SwitchButton /></el-icon> 退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>
      <main class="content">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { approvalApi } from '@/api'

const route = useRoute()
const authStore = useAuthStore()

const isAuthenticated = computed(() => authStore.isAuthenticated)
const isShipper = computed(() => authStore.user?.role === 'shipper')
const isCarrier = computed(() => authStore.user?.role === 'carrier')
const isReceiver = computed(() => authStore.user?.role === 'receiver')
const isAdmin = computed(() => authStore.user?.role === 'admin')

const activeMenu = computed(() => route.path)
const pageTitle = computed(() => route.meta?.title as string || '')
const pendingApprovalCount = ref(0)

const roleTagType = computed(() => {
  const m: Record<string, string> = { admin: 'danger', shipper: 'primary', carrier: 'success', receiver: 'warning' }
  return m[authStore.user?.role || ''] || 'info'
})
const roleLabel = computed(() => {
  const m: Record<string, string> = { admin: '管理员', shipper: '托运人', carrier: '承运人', receiver: '收货人' }
  return m[authStore.user?.role || ''] || '用户'
})

onMounted(async () => {
  if (authStore.isAuthenticated) {
    try {
      const res: any = await approvalApi.pendingCount()
      pendingApprovalCount.value = res?.pending_count || 0
    } catch { /* ignore */ }
  }
})

async function handleLogout() {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '确认退出', { type: 'warning' })
  } catch { return }
  authStore.logout()
}
</script>

<style scoped lang="scss">
.app-layout {
  display: flex;
  height: 100vh;
  overflow: hidden;
}

.sidebar {
  width: 230px;
  min-width: 230px;
  background: var(--color-bg-sidebar);
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--color-border-light);
  box-shadow: 2px 0 8px rgba(0,0,0,0.04);

  .sidebar-logo {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 20px 16px;
    color: var(--color-primary);
    border-bottom: 1px solid var(--color-border-light);

    .logo-text {
      font-size: 16px;
      font-weight: 700;
      white-space: nowrap;
    }
  }

  .sidebar-footer {
    margin-top: auto;
    padding: 16px;
    font-size: 11px;
    color: var(--color-text-muted);
    text-align: center;
    border-top: 1px solid var(--color-border-light);
  }
}

.main-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.top-bar {
  height: 56px;
  background: var(--color-bg-card);
  border-bottom: 1px solid var(--color-border-light);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  flex-shrink: 0;
}

.top-actions {
  display: flex;
  align-items: center;
  gap: 16px;

  .user-info {
    display: flex;
    align-items: center;
    gap: 8px;
    cursor: pointer;
    padding: 4px 8px;
    border-radius: 8px;
    transition: background 0.2s;
    &:hover { background: var(--color-bg); }
    .username { font-size: 14px; font-weight: 500; }
  }
}

.content {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  background: var(--color-bg);
}

.fade-enter-active, .fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from, .fade-leave-to {
  opacity: 0;
}
</style>
