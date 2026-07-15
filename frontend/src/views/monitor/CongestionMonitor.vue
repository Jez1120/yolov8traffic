<template>
  <div class="congestion-monitor">
    <el-row :gutter="20">
      <el-col :span="16">
        <el-card>
          <template #header>
            <div class="card-header">
              <div class="header-title"><span class="title-dot"></span>拥堵热力图 - 实时监控</div>
              <div class="header-actions">
                <el-select v-model="deviceId" placeholder="选择设备" size="small" style="width:150px" :disabled="isStreaming">
                  <el-option v-for="d in deviceList" :key="d.device_id" :label="d.device_name || d.device_id" :value="d.device_id" />
                </el-select>
                <el-radio-group v-model="playMode" size="small" :disabled="isStreaming">
                  <el-radio-button value="flv">FLV低延迟</el-radio-button>
                  <el-radio-button value="ws">WebSocket</el-radio-button>
                </el-radio-group>
                <el-button :type="isStreaming ? 'danger' : 'primary'" size="small" @click="toggleStream">
                  {{ isStreaming ? '停止' : '开始' }}监控
                </el-button>
                <VideoUploadBtn :device-id="deviceId" :disabled="isStreaming" @uploaded="onVideoUploaded" />
              </div>
            </div>
          </template>
          <VideoStream
            ref="videoRef"
            :device-id="deviceId"
            :height="450"
            :mode="playMode"
            :flv-url="currentFlvUrl"
            @status-change="onStatusChange"
            @detection-update="onDetectionUpdate"
          />
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card class="status-card">
          <template #header>
            <div class="card-header">
              <span class="header-title"><span class="title-dot"></span>实时拥堵统计</span>
              <el-tag :type="congestionLevelTag" size="small" effect="dark">{{ congestionLevelText }}</el-tag>
            </div>
          </template>
          <div class="stat-row">
            <span class="stat-label">当前车辆数</span>
            <span class="stat-value mono">{{ congestion.total_vehicles || 0 }}</span>
          </div>
          <el-divider />
          <div class="zone-list">
            <div v-for="zone in topZones" :key="zone.row + '_' + zone.col" class="zone-item">
              <span class="zone-label">区域 {{ zone.row }}-{{ zone.col }}</span>
              <el-progress :percentage="Math.min(zone.density * 100, 100)" :color="getCongestionColor(zone.level)" :stroke-width="8" :show-text="false" />
              <span class="zone-count mono">{{ zone.vehicle_count }}辆</span>
            </div>
            <el-empty v-if="topZones.length === 0" description="等待数据..." :image-size="50" />
          </div>
        </el-card>

        <el-card style="margin-top:16px">
          <template #header><span class="header-title"><span class="title-dot"></span>拥堵等级</span></template>
          <div class="legend">
            <div class="legend-item"><span class="legend-dot" style="background:#22c55e"></span>畅通</div>
            <div class="legend-item"><span class="legend-dot" style="background:#f59e0b"></span>缓行</div>
            <div class="legend-item"><span class="legend-dot" style="background:#ef4444"></span>拥堵</div>
            <div class="legend-item"><span class="legend-dot" style="background:#6b7280"></span>严重</div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { deviceAPI } from '@/api'
import VideoStream from '@/components/VideoStream.vue'
import VideoUploadBtn from '@/components/VideoUploadBtn.vue'

const videoRef = ref()
const deviceId = ref(import.meta.env.VITE_DEFAULT_ROAD_DEVICE || 'camera_002')
const deviceList = ref([])
const isStreaming = ref(false)
const congestion = ref({})
const playMode = ref('ws')
const currentFlvUrl = ref('')
const streamStatus = ref('stopped')

const topZones = computed(() => {
  const heatmap = congestion.value.heatmap || []
  return heatmap.filter(z => z.vehicle_count > 0).sort((a, b) => b.vehicle_count - a.vehicle_count).slice(0, 8)
})

const congestionLevelTag = computed(() => {
  // 优先使用后端计算的level_text，回退到前端计算
  const text = congestion.value.level_text
  if (text === '严重拥堵') return 'danger'
  if (text === '拥堵') return 'warning'
  if (text === '缓行') return 'warning'
  return 'success'
})

const congestionLevelText = computed(() => {
  // 优先使用后端返回的level_text（基于网格聚合热力图计算）
  if (congestion.value.level_text) return congestion.value.level_text
  // 回退: 基于车辆总数估算
  const t = congestion.value.total_vehicles || 0
  if (t > 15) return '严重拥堵'
  if (t > 8) return '拥堵'
  if (t > 3) return '缓行'
  return '畅通'
})

const loadDevices = async () => {
  try {
    const res = await deviceAPI.getList()
    deviceList.value = res.data || []
    updateFlvUrl()
  } catch (error) { console.error('加载设备列表失败:', error) }
}

const updateFlvUrl = () => {
  const device = deviceList.value.find(d => d.device_id === deviceId.value)
  if (device && device.flv_url) {
    currentFlvUrl.value = device.flv_url
  } else {
    currentFlvUrl.value = `http://${import.meta.env.VITE_ZLMEDIA_HOST || 'localhost'}:${import.meta.env.VITE_ZLMEDIA_HTTP_PORT || '8080'}/live/${deviceId.value}.live.mp4`
  }
}

const toggleStream = async () => {
  if (isStreaming.value) { await videoRef.value.stop(); isStreaming.value = false }
  else { updateFlvUrl(); await videoRef.value.start(); isStreaming.value = true }
}

const onStatusChange = (status) => { if (status === 'error') ElMessage.warning('视频流连接失败') }
const onDetectionUpdate = (data) => { if (data.congestion) congestion.value = data.congestion }
const onVideoUploaded = async (data) => {
  // 上传视频后后端已启动流，前端只需连接WebSocket
  playMode.value = 'ws'
  try {
    await videoRef.value.start(true)
    isStreaming.value = true
    streamStatus.value = 'connecting'
  } catch (e) {
    ElMessage.error('启动视频流失败')
  }
}
const getCongestionColor = (level) => { return ['#22c55e', '#f59e0b', '#ef4444', '#6b7280'][Math.min(level, 3)] }

onMounted(() => { loadDevices() })
</script>

<style scoped>
.card-header { display: flex; justify-content: space-between; align-items: center; }
.header-title { display: flex; align-items: center; gap: 8px; font-weight: 600; font-size: 14px; color: var(--text-primary); }
.title-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--accent-primary); }
.header-actions { display: flex; align-items: center; gap: 8px; }

.stat-row { display: flex; justify-content: space-between; align-items: center; padding: 8px 0; }
.stat-label { font-size: 13px; color: var(--text-tertiary); }
.stat-value { font-size: 20px; font-weight: 700; color: var(--text-primary); }
.mono { font-family: 'JetBrains Mono', monospace; }

.zone-list { display: flex; flex-direction: column; gap: 10px; }
.zone-item { display: flex; align-items: center; gap: 8px; }
.zone-label { width: 60px; font-size: 12px; color: var(--text-tertiary); }
.zone-item .el-progress { flex: 1; }
.zone-count { width: 40px; font-size: 12px; color: var(--text-secondary); text-align: right; }

.legend { display: flex; flex-direction: column; gap: 8px; }
.legend-item { display: flex; align-items: center; gap: 8px; font-size: 13px; color: var(--text-secondary); }
.legend-dot { width: 12px; height: 12px; border-radius: 3px; }
</style>
