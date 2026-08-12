<template>
  <div class="app-layout">
    <!-- 侧边栏 -->
    <aside class="sidebar">
      <div class="sidebar-logo">
        <el-icon :size="28"><PictureFilled /></el-icon>
        <span class="logo-text">湘通智链</span>
      </div>
      <el-menu :default-active="activeMenu" router background-color="transparent" text-color="#8899aa" active-text-color="#f0a500">
        <el-menu-item index="/dashboard">
          <el-icon><DataAnalysis /></el-icon>
          <span>首页看板</span>
        </el-menu-item>

        <!-- 大宗换装优化 -->
        <el-sub-menu index="bulk-group">
          <template #title>
            <el-icon><Box /></el-icon>
            <span>大宗换装优化</span>
          </template>
          <el-menu-item index="/bulk/orders">订单管理</el-menu-item>
          <el-menu-item index="/bulk/optimization">换装优化</el-menu-item>
          <el-menu-item index="/bulk/results">优化结果</el-menu-item>
        </el-sub-menu>

        <!-- 有色路径优化 -->
        <el-sub-menu index="nf-group">
          <template #title>
            <el-icon><TrendCharts /></el-icon>
            <span>有色路径优化</span>
          </template>
          <el-menu-item index="/nf/orders">订单管理</el-menu-item>
          <el-menu-item index="/nf/optimization">路径优化</el-menu-item>
          <el-menu-item index="/nf/results">优化结果</el-menu-item>
        </el-sub-menu>

        <!-- 公共功能 -->
        <el-sub-menu index="shared-group">
          <template #title>
            <el-icon><Menu /></el-icon>
            <span>公共功能</span>
          </template>
          <el-menu-item index="/nodes">节点监控</el-menu-item>
          <el-menu-item index="/emission">环保追踪</el-menu-item>
          <el-menu-item index="/waybills">电子运单</el-menu-item>
          <el-menu-item index="/visualization">路径可视化</el-menu-item>
          <el-menu-item index="/settings">系统设置</el-menu-item>
        </el-sub-menu>
      </el-menu>
      <div class="sidebar-footer">
        <span>v2.0.0 | 2024</span>
      </div>
    </aside>

    <!-- 主内容区 -->
    <div class="main-area">
      <header class="top-bar">
        <div class="breadcrumb">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item v-if="pageTitle">{{ pageTitle }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="top-actions">
          <el-tag type="success" size="small" effect="dark">🟢 系统运行中</el-tag>
          <el-dropdown v-if="authStore.user" trigger="click">
            <span class="user-info">
              <el-icon :size="18"><User /></el-icon>
              <span>{{ authStore.user.username }}</span>
              <el-tag size="small" :type="authStore.user.role === 'admin' ? 'warning' : 'info'" effect="dark">
                {{ authStore.user.role === 'admin' ? '管理员' : '用户' }}
              </el-tag>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item disabled>
                  <span style="color:var(--color-text-muted);">{{ authStore.user.email }}</span>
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
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const authStore = useAuthStore()

const activeMenu = computed(() => {
  // 对于子菜单中的项，返回具体路径
  return route.path
})
const pageTitle = computed(() => route.meta?.title as string || '')

async function handleLogout() {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '确认退出', { type: 'warning' })
  } catch {
    return
  }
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
  width: 220px;
  min-width: 220px;
  background: var(--color-bg-sidebar);
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--color-border);

  .sidebar-logo {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 20px;
    color: var(--color-accent);
    border-bottom: 1px solid var(--color-border);

    .logo-text {
      font-size: 18px;
      font-weight: 700;
      letter-spacing: 2px;
    }
  }

  .sidebar-footer {
    margin-top: auto;
    padding: 16px 20px;
    font-size: 11px;
    color: var(--color-text-muted);
    text-align: center;
    border-top: 1px solid var(--color-border);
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
  border-bottom: 1px solid var(--color-border);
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
    color: var(--color-text-light);
    cursor: pointer;
    font-size: 14px;

    &:hover { color: var(--color-accent); }
  }
}

.content {
  flex: 1;
  overflow-y: auto;
  padding: 20px 24px;
}

.fade-enter-active, .fade-leave-active {
  transition: opacity 0.25s ease;
}
.fade-enter-from, .fade-leave-to {
  opacity: 0;
}
</style>
