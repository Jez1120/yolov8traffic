<template>
  <div class="gate-monitor">
    <el-row :gutter="20">
      <el-col :span="16">
        <el-card class="video-card">
          <template #header>
            <div class="card-header">
              <div class="header-title">
                <span class="title-dot"></span>
                <span>闸机监控</span>
                <el-tag v-if="isStreaming" :type="streamStatusTag" size="small" effect="dark" class="status-tag">
                  {{ streamStatusText }}
                </el-tag>
              </div>
              <div class="header-actions">
                <el-select v-model="deviceId" placeholder="选择设备" size="small" style="width:150px" :disabled="isStreaming" @change="onDeviceChange">
                  <el-option v-for="d in deviceList" :key="d.device_id" :label="d.device_name || d.device_id" :value="d.device_id" />
                </el-select>
                <!-- 模式切换 -->
                <el-radio-group v-model="playMode" size="small" :disabled="isStreaming">
                  <el-radio-button value="flv">FLV低延迟</el-radio-button>
                  <el-radio-button value="ws">WebSocket</el-radio-button>
                </el-radio-group>
                <el-button :type="isStreaming ? 'danger' : 'primary'" size="small" @click="toggleStream">
                  {{ isStreaming ? '停止' : '开始' }}
                </el-button>
                <VideoUploadBtn :device-id="deviceId" :disabled="isStreaming" @uploaded="onVideoUploaded" />
              </div>
            </div>
          </template>
          <div class="video-container">
            <!-- FLV模式 -->
            <FlvPlayer
              v-if="playMode === 'flv'"
              ref="flvPlayerRef"
              :url="currentFlvUrl"
              :device-id="deviceId"
              :height="480"
              @status-change="onFlvStatusChange"
              @error="onFlvError"
            />
            <!-- WebSocket模式（原有方式，保留备用） -->
            <template v-else>
              <img v-if="frameUrl" :src="frameUrl" class="video-frame" />
              <div v-else class="video-placeholder">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#4b5563" stroke-width="1.5"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>
                <p>{{ isStreaming ? '连接中...' : '未启动视频流' }}</p>
              </div>
            </template>
            <!-- 检测结果叠加层 -->
            <div v-if="detectionResults.length > 0" class="detection-overlay">
              <div v-for="(r, i) in detectionResults" :key="i" class="detection-box" :style="getBoxStyle(r)">
                <span class="det-label">{{ r.plate_number || r.label }}</span>
                <span class="det-conf">{{ (r.confidence * 100).toFixed(0) }}%</span>
              </div>
            </div>
            <!-- 流信息叠加 -->
            <div v-if="isStreaming && playMode === 'ws' && frameUrl" class="stream-info">
              <span class="info-badge">{{ streamInfo.fps_actual || 0 }} FPS</span>
              <span class="info-badge">{{ deviceId }}</span>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card class="records-card">
          <template #header>
            <div class="card-header">
              <span class="header-title"><span class="title-dot"></span>识别记录</span>
              <el-button link type="primary" size="small" @click="loadPlates">刷新</el-button>
            </div>
          </template>
          <el-table :data="recentPlates" max-height="320" v-loading="loading" size="small">
            <el-table-column prop="plate_number" label="车牌号" width="100">
              <template #default="{ row }">
                <span class="plate-text">{{ row.plate_number }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="detect_time" label="时间" width="80">
              <template #default="{ row }">{{ formatTime(row.detect_time) }}</template>
            </el-table-column>
            <el-table-column prop="is_in_whitelist" label="状态">
              <template #default="{ row }">
                <el-tag :type="row.is_in_whitelist ? 'success' : 'danger'" size="small" effect="dark">
                  {{ row.is_in_whitelist ? '白名单' : '未登记' }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>

        <el-card class="stats-card">
          <template #header>
            <span class="header-title"><span class="title-dot"></span>今日统计</span>
          </template>
          <div class="stats-grid">
            <div class="stat-item">
              <span class="stat-value">{{ stats.total }}</span>
              <span class="stat-label">识别总数</span>
            </div>
            <div class="stat-item">
              <span class="stat-value accent">{{ stats.whitelist_count }}</span>
              <span class="stat-label">白名单车辆</span>
            </div>
          </div>
        </el-card>

        <el-card v-if="isStreaming" class="stream-card">
          <template #header>
            <span class="header-title"><span class="title-dot"></span>流状态</span>
          </template>
          <div class="stream-stats">
            <div class="stream-row"><span class="stream-label">模式</span><span class="stream-value">{{ playMode === 'flv' ? 'fMP4低延迟' : 'WebSocket' }}</span></div>
            <div class="stream-row"><span class="stream-label">状态</span><span class="stream-value">{{ streamInfo.status || '-' }}</span></div>
            <div class="stream-row" v-if="playMode === 'ws'"><span class="stream-label">帧率</span><span class="stream-value mono">{{ streamInfo.fps_actual || 0 }} FPS</span></div>
            <div class="stream-row" v-if="playMode === 'ws'"><span class="stream-label">帧数</span><span class="stream-value mono">{{ streamInfo.frame_count || 0 }}</span></div>
            <div class="stream-row" v-if="playMode === 'flv'"><span class="stream-label">fMP4地址</span><span class="stream-value mono flv-url">{{ currentFlvUrl }}</span></div>
            <div class="stream-row"><span class="stream-label">运行</span><span class="stream-value mono">{{ formatUptime(streamInfo.uptime) }}</span></div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getPlateRecords, getTodayStats } from '@/api/plates'
import { streamAPI, deviceAPI } from '@/api'
import FlvPlayer from '@/components/FlvPlayer.vue'
import VideoUploadBtn from '@/components/VideoUploadBtn.vue'

const loading = ref(false)
const recentPlates = ref([])
const stats = ref({ total: 0, whitelist_count: 0 })
const frameUrl = ref('')
const isStreaming = ref(false)
const deviceId = ref(import.meta.env.VITE_DEFAULT_GATE_DEVICE || 'camera_001')
const deviceList = ref([])
const detectionResults = ref([])
const streamInfo = ref({})
const playMode = ref('ws')  // 'flv' 或 'ws'
const currentFlvUrl = ref('')

const flvPlayerRef = ref(null)
let ws = null
let reconnectTimer = null
let statusTimer = null
let detectionWs = null
let detectionReconnectTimer = null
let detectionHeartbeatTimer = null

const streamStatusTag = computed(() => {
  const s = streamInfo.value.status
  if (s === 'connected' || s === 'playing') return 'success'
  if (s === 'connecting') return 'warning'
  if (s === 'error') return 'danger'
  return 'info'
})

const streamStatusText = computed(() => {
  const s = streamInfo.value.status
  if (s === 'connected' || s === 'playing') return '实时传输中'
  if (s === 'connecting') return '连接中...'
  if (s === 'error') return '连接失败'
  return '未知'
})

const loadDevices = async () => {
  try {
    const res = await deviceAPI.getList()
    deviceList.value = res.data || []
    // 自动获取FLV地址
    updateFlvUrl()
  } catch (error) { console.error('加载设备列表失败:', error) }
}

const updateFlvUrl = () => {
  const device = deviceList.value.find(d => d.device_id === deviceId.value)
  if (device && device.flv_url) {
    currentFlvUrl.value = device.flv_url
  } else {
    // 手动拼接
    currentFlvUrl.value = `http://${import.meta.env.VITE_ZLMEDIA_HOST || 'localhost'}:${import.meta.env.VITE_ZLMEDIA_HTTP_PORT || '8080'}/live/${deviceId.value}.live.mp4`
  }
}

const onDeviceChange = () => { updateFlvUrl() }

const toggleStream = async () => {
  if (isStreaming.value) { stopStream() } else { await startStream() }
}

const startStream = async () => {
  try {
    // 启动后端AI推理
    const startRes = await streamAPI.start(deviceId.value)
    // 从启动响应获取FLV地址
    if (startRes.data?.flv_url) {
      currentFlvUrl.value = startRes.data.flv_url
    }

    if (playMode.value === 'flv') {
      // FLV模式：前端直接拉流
      if (flvPlayerRef.value && currentFlvUrl.value) {
        flvPlayerRef.value.initPlayer(currentFlvUrl.value)
      }
      isStreaming.value = true
      streamInfo.value = { status: 'connecting' }
      // 连接检测数据WebSocket
      connectDetectionWs()
    } else {
      // WebSocket模式：原有逻辑
      connectWebSocket()
      isStreaming.value = true
      streamInfo.value = { status: 'connecting' }
    }

    startStatusPolling()
    ElMessage.success('视频流已启动')
  } catch (error) {
    ElMessage.error('启动视频流失败: ' + (error.response?.data?.detail || error.message))
  }
}

const stopStream = async () => {
  try {
    // 停止FLV播放器
    if (flvPlayerRef.value) {
      flvPlayerRef.value.destroyPlayer()
    }
    // 停止WebSocket
    if (ws) { ws.close(); ws = null }
    if (reconnectTimer) { clearTimeout(reconnectTimer); reconnectTimer = null }
    // 停止检测数据WebSocket
    disconnectDetectionWs()
    if (statusTimer) { clearInterval(statusTimer); statusTimer = null }
    await streamAPI.stop(deviceId.value)
    isStreaming.value = false
    frameUrl.value = ''
    streamInfo.value = {}
    detectionResults.value = []
    ElMessage.success('视频流已停止')
  } catch (error) { ElMessage.error('停止视频流失败') }
}

// ===== FLV模式检测数据WebSocket =====
const connectDetectionWs = () => {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const token = localStorage.getItem('token') || ''
  const wsUrl = `${protocol}//${window.location.host}/ws/detection/${deviceId.value}?token=${token}`
  detectionWs = new WebSocket(wsUrl)
  detectionWs.onopen = () => {
    detectionHeartbeatTimer = setInterval(() => {
      if (detectionWs && detectionWs.readyState === WebSocket.OPEN) {
        detectionWs.send(JSON.stringify({ type: 'ping' }))
      }
    }, 30000)
  }
  detectionWs.onmessage = (event) => {
    try {
      const json = JSON.parse(event.data)
      if (json.type === 'pong') return
      if (json.type === 'detection') {
        detectionResults.value = json.detections || []
        if (streamInfo.value.status !== 'connected') {
          streamInfo.value = { ...streamInfo.value, status: 'connected' }
        }
      }
    } catch (e) {}
  }
  detectionWs.onclose = () => {
    if (detectionHeartbeatTimer) { clearInterval(detectionHeartbeatTimer); detectionHeartbeatTimer = null }
    if (isStreaming.value && playMode.value === 'flv') {
      detectionReconnectTimer = setTimeout(() => connectDetectionWs(), 3000)
    }
  }
}

const disconnectDetectionWs = () => {
  if (detectionHeartbeatTimer) { clearInterval(detectionHeartbeatTimer); detectionHeartbeatTimer = null }
  if (detectionWs) { detectionWs.close(); detectionWs = null }
  if (detectionReconnectTimer) { clearTimeout(detectionReconnectTimer); detectionReconnectTimer = null }
}

// ===== WebSocket模式（原有逻辑，保留备用） =====
const connectWebSocket = () => {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const token = localStorage.getItem('token') || ''
  const wsUrl = `${protocol}//${window.location.host}/ws/video/${deviceId.value}?token=${token}`
  ws = new WebSocket(wsUrl)
  ws.onmessage = (event) => {
    try {
      const data = event.data
      try {
        const json = JSON.parse(data)
        if (json.type === 'status') { streamInfo.value = json.data; return }
        if (json.type === 'frame_with_detection') {
          frameUrl.value = 'data:image/jpeg;base64,' + json.frame
          detectionResults.value = json.detections || []
          if (streamInfo.value.status !== 'connected') streamInfo.value = { ...streamInfo.value, status: 'connected' }
          return
        }
      } catch (e) {}
      if (data && data.length > 100) {
        frameUrl.value = 'data:image/jpeg;base64,' + data
        if (streamInfo.value.status !== 'connected') streamInfo.value = { ...streamInfo.value, status: 'connected' }
      }
    } catch (error) { console.error('处理WebSocket消息失败:', error) }
  }
  ws.onclose = () => {
    if (isStreaming.value) { reconnectTimer = setTimeout(() => connectWebSocket(), 3000) }
  }
}

const onFlvStatusChange = (status) => {
  if (status === 'playing') {
    streamInfo.value = { ...streamInfo.value, status: 'connected' }
  }
}

const onFlvError = (err) => {
  streamInfo.value = { ...streamInfo.value, status: 'error' }
}

const onVideoUploaded = async (data) => {
  // 上传视频后后端已启动流，前端只需连接WebSocket
  playMode.value = 'ws'
  isStreaming.value = true
  streamInfo.value = { status: 'connecting' }
  connectWebSocket()
  startStatusPolling()
}

const startStatusPolling = () => {
  statusTimer = setInterval(async () => {
    if (!isStreaming.value) return
    try {
      const res = await streamAPI.getStatus(deviceId.value)
      if (res.data) streamInfo.value = { ...streamInfo.value, ...res.data }
    } catch (error) {}
  }, 5000)
}

const loadPlates = async () => {
  loading.value = true
  try {
    const res = await getPlateRecords({ limit: 10 })
    recentPlates.value = res.data || []
  } catch (error) { console.error('加载车牌记录失败:', error) }
  finally { loading.value = false }
}

const loadStats = async () => {
  try {
    const res = await getTodayStats()
    stats.value = res.data
  } catch (error) { console.error('加载统计失败:', error) }
}

const formatTime = (time) => { if (!time) return '-'; return new Date(time).toLocaleTimeString() }
const formatUptime = (s) => { if (!s) return '0s'; const m = Math.floor(s / 60); return m > 0 ? `${m}m${s%60}s` : `${s}s` }
const getBoxStyle = (r) => {
  const b = r.bbox || [r.x, r.y, r.width, r.height]
  return { left: `${b[0]}px`, top: `${b[1]}px`, width: `${b[2]}px`, height: `${b[3]}px` }
}

onMounted(() => { loadDevices(); loadPlates(); loadStats() })
onUnmounted(() => {
  if (ws) ws.close()
  if (reconnectTimer) clearTimeout(reconnectTimer)
  if (statusTimer) clearInterval(statusTimer)
  disconnectDetectionWs()
  if (flvPlayerRef.value) flvPlayerRef.value.destroyPlayer()
})
</script>

<style scoped>
.gate-monitor { height: 100%; }

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 14px;
  color: var(--text-primary);
}

.title-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent-primary);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-tag { margin-left: 4px; }

.video-container {
  width: 100%;
  height: 480px;
  background: #000;
  border-radius: var(--radius-sm);
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.video-frame { max-width: 100%; max-height: 100%; object-fit: contain; }

.video-placeholder {
  text-align: center;
  color: var(--text-tertiary);
  font-size: 13px;
}

.video-placeholder p { margin-top: 12px; }

.detection-overlay {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.detection-box {
  position: absolute;
  border: 2px solid var(--accent-success);
  background: rgba(34, 197, 94, 0.08);
  border-radius: 4px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.det-label {
  color: var(--accent-success);
  font-size: 12px;
  font-weight: 700;
  font-family: 'JetBrains Mono', monospace;
  text-shadow: 0 1px 3px rgba(0,0,0,0.8);
}

.det-conf {
  color: rgba(34, 197, 94, 0.8);
  font-size: 10px;
  font-family: 'JetBrains Mono', monospace;
}

.stream-info {
  position: absolute;
  top: 10px;
  left: 10px;
  display: flex;
  gap: 6px;
  z-index: 10;
}

.info-badge {
  background: rgba(0, 0, 0, 0.7);
  color: var(--accent-success);
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  font-family: 'JetBrains Mono', monospace;
  backdrop-filter: blur(4px);
}

.plate-text {
  font-family: 'JetBrains Mono', monospace;
  font-weight: 600;
  color: var(--text-primary);
}

.stats-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.stat-item {
  text-align: center;
  padding: 12px;
  background: var(--bg-elevated);
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-primary);
}

.stat-value {
  display: block;
  font-size: 28px;
  font-weight: 700;
  font-family: 'JetBrains Mono', monospace;
  color: var(--text-primary);
  line-height: 1.2;
}

.stat-value.accent { color: var(--accent-primary-light); }

.stat-label {
  display: block;
  font-size: 11px;
  color: var(--text-tertiary);
  margin-top: 4px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.stream-stats { display: flex; flex-direction: column; gap: 8px; }

.stream-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 0;
  border-bottom: 1px solid var(--border-primary);
}

.stream-row:last-child { border-bottom: none; }

.stream-label { font-size: 12px; color: var(--text-tertiary); }

.stream-value { font-size: 13px; color: var(--text-primary); font-weight: 500; }
.stream-value.mono { font-family: 'JetBrains Mono', monospace; }

.flv-url {
  font-size: 10px;
  word-break: break-all;
  max-width: 180px;
  text-align: right;
}

.records-card, .stats-card, .stream-card { margin-bottom: 16px; }
</style>
