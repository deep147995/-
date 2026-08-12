<template>
  <div class="shipment-map-wrapper">
    <div ref="mapContainer" class="map-container"></div>

    <!-- 图例 -->
    <div class="map-legend" v-if="hasRoute">
      <div class="legend-item">
        <span class="legend-dot" style="background:#0F9D58;"></span> 已完成
      </div>
      <div class="legend-item">
        <span class="legend-dot" style="background:#F4B400;"></span> 当前位置
      </div>
      <div class="legend-item">
        <span class="legend-dot" style="background:#9AA0A6;"></span> 待到达
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, nextTick, onBeforeUnmount } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { nodeApi } from '@/api'

const props = defineProps<{
  routeNodes?: Array<{ id: number; name: string; lat: number; lng: number }>
  pathNames?: string[]
  events?: Array<{ node_name: string; event_type: string; location: string; label: string }>
  currentStatus?: string
}>()

const mapContainer = ref<HTMLElement | null>(null)
let mapInstance: L.Map | null = null
let markersLayer: L.LayerGroup | null = null
let routeLayer: L.LayerGroup | null = null

const hasRoute = ref(false)

// 默认图标修复 (Leaflet 默认图标在打包后路径失效)
function fixIcon() {
  // eslint-disable-next-line
  delete (L.Icon.Default.prototype as any)._getIconUrl
  L.Icon.Default.mergeOptions({
    iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
    iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
    shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  })
}

// 自定义图标
function createIcon(color: string, size: number = 28): L.DivIcon {
  return L.divIcon({
    html: `<div style="
      width:${size}px;height:${size}px;
      background:${color};
      border:3px solid #fff;
      border-radius:50%;
      box-shadow:0 2px 8px rgba(0,0,0,0.3);
      display:flex;align-items:center;justify-content:center;
      color:#fff;font-size:12px;font-weight:bold;
    ">●</div>`,
    className: '',
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  })
}

function getLastEventIndex(): number {
  if (!props.events || !props.routeNodes) return -1
  const eventLocations = props.events.map(e => e.node_name || e.location)
  for (let i = props.routeNodes.length - 1; i >= 0; i--) {
    const node = props.routeNodes[i]
    if (eventLocations.some(loc => loc.includes(node.name) || node.name.includes(loc))) {
      return i
    }
  }
  // fallback: 根据事件数量估算进度
  if (props.events.length > 0 && props.currentStatus === 'in_transit') return 1
  if (props.currentStatus === 'delivered' || props.currentStatus === 'completed') {
    return props.routeNodes.length - 1
  }
  return props.currentStatus === 'pending' ? -1 : 0
}

onMounted(async () => {
  await nextTick()
  if (!mapContainer.value) return

  fixIcon()

  mapInstance = L.map(mapContainer.value, {
    center: [28.2, 112.9], // 湖南省中心
    zoom: 7,
    zoomControl: true,
  })

  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap',
    maxZoom: 18,
  }).addTo(mapInstance)

  markersLayer = L.layerGroup().addTo(mapInstance)
  routeLayer = L.layerGroup().addTo(mapInstance)

  renderMap()
})

onBeforeUnmount(() => {
  if (mapInstance) {
    mapInstance.remove()
    mapInstance = null
  }
})

watch(() => [props.routeNodes, props.events], () => {
  renderMap()
}, { deep: true })

async function renderMap() {
  if (!mapInstance || !markersLayer || !routeLayer) return

  markersLayer.clearLayers()
  routeLayer.clearLayers()

  let nodes = props.routeNodes || []

  // 如果没有直接传节点坐标，尝试通过 pathNames 获取
  if (nodes.length === 0 && props.pathNames && props.pathNames.length > 0) {
    nodes = await resolveNodesByName(props.pathNames)
  }

  if (nodes.length === 0) {
    hasRoute.value = false
    return
  }

  hasRoute.value = true
  const lastIdx = getLastEventIndex()

  // 绘制路线
  const allCoords: [number, number][] = nodes.map(n => [n.lat, n.lng])
  const completedCoords: [number, number][] = lastIdx >= 0
    ? allCoords.slice(0, lastIdx + 1)
    : []

  // 已完成段（实线）
  if (completedCoords.length >= 2) {
    L.polyline(completedCoords, {
      color: '#0F9D58', weight: 4, opacity: 0.9,
    }).addTo(routeLayer)
  }

  // 未完成段（虚线）
  if (lastIdx >= 0 && lastIdx < allCoords.length - 1) {
    const pendingCoords = allCoords.slice(lastIdx)
    L.polyline(pendingCoords, {
      color: '#9AA0A6', weight: 3, opacity: 0.5, dashArray: '8, 6',
    }).addTo(routeLayer)
  } else if (lastIdx < 0 && allCoords.length >= 2) {
    // 全部未开始
    L.polyline(allCoords, {
      color: '#9AA0A6', weight: 3, opacity: 0.5, dashArray: '8, 6',
    }).addTo(routeLayer)
  }

  // 绘制节点标记
  nodes.forEach((node, idx) => {
    let color = '#9AA0A6' // 灰色：待到达
    let label = ''

    if (idx === 0) {
      color = '#1A73E8'   // 蓝色：起点
      label = '起'
    } else if (idx === nodes.length - 1) {
      color = idx <= lastIdx ? '#0F9D58' : '#9AA0A6'
      label = '终'
    } else if (idx <= lastIdx && lastIdx >= 0) {
      color = '#0F9D58'   // 绿色：已通过
    } else if (idx === lastIdx + 1 && props.currentStatus === 'in_transit') {
      color = '#F4B400'   // 黄色：当前位置
    }

    const icon = createIcon(color, idx === 0 || idx === nodes.length - 1 ? 32 : 24)

    const marker = L.marker([node.lat, node.lng], { icon })
      .bindPopup(`
        <strong>${node.name}</strong><br/>
        <span style="font-size:12px;color:#5F6368;">
          ${idx === 0 ? '📦 起点' : idx === nodes.length - 1 ? '📍 终点' : '🔄 中转节点'}
          ${idx <= lastIdx && lastIdx >= 0 ? ' ✅ 已通过' : ''}
          ${idx === lastIdx + 1 && props.currentStatus === 'in_transit' ? ' 🚚 当前位置' : ''}
        </span>
      `)
      .addTo(markersLayer)
  })

  // 自动缩放到显示全部节点
  const bounds = L.latLngBounds(allCoords)
  mapInstance.fitBounds(bounds, { padding: [50, 50] })
}

// 解析节点名称到坐标
async function resolveNodesByName(names: string[]): Promise<Array<{ id: number; name: string; lat: number; lng: number }>> {
  try {
    const allNodes: any = await nodeApi.list({})
    const nodesArr = Array.isArray(allNodes) ? allNodes : (allNodes?.data || allNodes?.items || [])

    return names
      .map((name: string) => {
        const found = nodesArr.find((n: any) =>
          n.name === name || n.name.includes(name) || name.includes(n.name)
        )
        if (found) {
          return { id: found.id, name: found.name, lat: found.lat, lng: found.lng }
        }
        return null
      })
      .filter(Boolean) as Array<{ id: number; name: string; lat: number; lng: number }>
  } catch {
    return []
  }
}
</script>

<style scoped lang="scss">
.shipment-map-wrapper {
  position: relative;
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid var(--color-border-light);
}

.map-container {
  width: 100%;
  height: 420px;
  z-index: 1;
}

.map-legend {
  position: absolute;
  bottom: 12px;
  left: 12px;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 8px;
  padding: 8px 14px;
  display: flex;
  gap: 14px;
  z-index: 1000;
  font-size: 12px;
  box-shadow: 0 1px 6px rgba(0,0,0,0.1);

  .legend-item {
    display: flex;
    align-items: center;
    gap: 6px;
    .legend-dot {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      display: inline-block;
    }
  }
}
</style>
