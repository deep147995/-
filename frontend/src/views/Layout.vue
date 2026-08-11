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
        <el-menu-item index="/orders">
          <el-icon><Document /></el-icon>
          <span>订单管理</span>
        </el-menu-item>
        <el-sub-menu index="opt">
          <template #title>
            <el-icon><Cpu /></el-icon>
            <span>智能优化中心</span>
          </template>
          <el-menu-item index="/optimization">单批次优化</el-menu-item>
          <el-menu-item index="/decision">方案决策分析</el-menu-item>
        </el-sub-menu>
        <el-menu-item index="/nodes">
          <el-icon><Monitor /></el-icon>
          <span>节点监控</span>
        </el-menu-item>
        <el-menu-item index="/emission">
          <el-icon><Sunny /></el-icon>
          <span>环保追踪</span>
        </el-menu-item>
        <el-menu-item index="/waybills">
          <el-icon><Tickets /></el-icon>
          <span>电子运单</span>
        </el-menu-item>
        <el-menu-item index="/scheduling">
          <el-icon><Connection /></el-icon>
          <span>协同调度</span>
        </el-menu-item>
        <el-menu-item index="/visualization">
          <el-icon><Location /></el-icon>
          <span>路径可视化</span>
        </el-menu-item>
        <el-menu-item index="/settings">
          <el-icon><Setting /></el-icon>
          <span>系统设置</span>
        </el-menu-item>
      </el-menu>
      <div class="sidebar-footer">
        <span>v1.0.0 | 2024</span>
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
          <el-tag type="warning" size="small" effect="dark">🟢 系统运行中</el-tag>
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

const route = useRoute()
const activeMenu = computed(() => route.path)
const pageTitle = computed(() => route.meta?.title as string || '')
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
