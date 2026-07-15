<template>
  <div class="video-stream">
    <div class="video-container" :style="{ height: height + 'px' }">
      <!-- FLV直拉模式 -->
      <template v-if="mode === 'flv'">
        <FlvPlayer
          ref="flvPlayerRef"
          :url="flvUrl"
          :device-id="deviceId"
          :height="height"
          @status-change="onFlvStatusChange"
          @error="onFlvError"
        />
      </template>

      <!-- WebSocket+Base64模式（原有方式，保留备用） -->
      <template v-else>
        <img v-if="frameUrl" :src="frameUrl" class="video-frame" />
        <div v-else class="video-placeholder">
          <el-icon :size="48"><VideoCamera /></el-icon>
          <p v-if="isStreaming && streamStatus === 'connecting'">正在连接视频流...</p>
          <p v-else-if="isStreaming && streamStatus === 'error'">连接失败</p>
          <p v-else>未启动视频流</p>
        </div>
      </template>

      <!-- 检测结果叠加层 -->
      <div v-if="detections.length > 0" class="detection-overlay">
        <div
          v-for="(det, index) in detections"
          :key="index"
          class="detection-box"
          :style="getBoxStyle(det)"
        >
          <div class="det-label">{{ det.plate_number || det.label }}</div>
          <div class="det-conf">{{ (det.confidence * 100).toFixed(0) }}%</div>
          <div v-if="det.track_id" class="det-track">ID:{{ det.track_id }}</div>
        </div>
      </div>

      <!-- 违停标记叠加 -->
      <div v-if="parkingViolations.length > 0" class="parking-overlay">
        <div
          v-for="(pv, index) in parkingViolations"
          :key="'pv'+index"
          class="parking-marker"
          :style="{ left: pv.position_x + 'px', top: pv.position_y + 'px' }"
        >
          <div class="parking-icon">!</div>
          <div class="parking-info">{{ pv.duration_seconds }}s</div>
        </div>
      </div>

      <!-- 流信息叠加（WebSocket模式） -->
      <div v-if="mode === 'ws' && isStreaming && frameUrl" class="stream-info-overlay">
        <span class="fps">{{ fpsActual }} FPS</span>
        <span class="device-id">{{ deviceId }}</span>
        <span v-if="detections.length > 0" class="det-count">{{ detections.length }} 目标</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onUnmounted } from 'vue'
import { streamAPI } from '@/api'
import FlvPlayer from '@/components/FlvPlayer.vue'

const props = defineProps({
  deviceId: { type: String, required: true },
  height: { type: Number, default: 400 },
  autoStart: { type: Boolean, default: false },
  // 播放模式: 'flv' = 前端直接拉HTTP-FLV流(低延迟), 'ws' = WebSocket+Base64(原有方式)
  mode: { type: String, default: 'flv' },
  // FLV流地址（flv模式下必传，格式: http://host:port/live/stream.flv）
  flvUrl: { type: String, default: '' }
})

const emit = defineEmits(['status-change', 'frame-received', 'detection-update'])

// ===== 通用状态 =====
const detections = ref([])
const parkingViolations = ref([])
const parkingZones = ref([])
const congestionData = ref(null)
const anomalyEvents = ref([])

// ===== WebSocket模式状态 =====
const frameUrl = ref('')
const isStreaming = ref(false)
const streamStatus = ref('stopped')
const fpsActual = ref(0)
let ws = null
let reconnectTimer = null

// ===== FLV模式状态 =====
const flvPlayerRef = ref(null)

// ===== 检测数据WebSocket（FLV模式下单独接收AI结果） =====
let detectionWs = null
let detectionReconnectTimer = null
let detectionHeartbeatTimer = null

const getBoxStyle = (det) => {
  const bbox = det.bbox || [0, 0, 0, 0]
  return {
    left: `${bbox[0]}px`,
    top: `${bbox[1]}px`,
    width: `${bbox[2]}px`,
    height: `${bbox[3]}px`
  }
}

// ==================== FLV模式方法 ====================

const onFlvStatusChange = (status) => {
  isStreaming.value = status === 'playing'
  streamStatus.value = status === 'playing' ? 'connected' : 'connecting'
  emit('status-change', streamStatus.value)
}

const onFlvError = (err) => {
  streamStatus.value = 'error'
  emit('status-change', 'error')
}

// FLV模式下连接检测数据WebSocket（只接收AI结果，不接收视频帧）
const connectDetectionWs = () => {
  if (props.mode !== 'flv') return

  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const token = localStorage.getItem('token') || ''
  const wsUrl = `${protocol}//${window.location.host}/ws/detection/${props.deviceId}?token=${token}`

  detectionWs = new WebSocket(wsUrl)

  detectionWs.onopen = () => {
    // 启动心跳定时器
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
        detections.value = json.detections || []
        parkingViolations.value = json.parking_violations || []
        parkingZones.value = json.parking_zones || []
        congestionData.value = json.congestion || null
        anomalyEvents.value = json.anomalies || []
        emit('detection-update', {
          detections: json.detections || [],
          parkingViolations: json.parking_violations || [],
          parkingZones: json.parking_zones || [],
          congestion: json.congestion || null,
          anomalies: json.anomalies || []
        })
      }
    } catch (e) {
      // ignore
    }
  }

  detectionWs.onclose = () => {
    if (detectionHeartbeatTimer) {
      clearInterval(detectionHeartbeatTimer)
      detectionHeartbeatTimer = null
    }
    if (isStreaming.value) {
      detectionReconnectTimer = setTimeout(() => connectDetectionWs(), 3000)
    }
  }
}

const disconnectDetectionWs = () => {
  if (detectionHeartbeatTimer) {
    clearInterval(detectionHeartbeatTimer)
    detectionHeartbeatTimer = null
  }
  if (detectionWs) {
    detectionWs.close()
    detectionWs = null
  }
  if (detectionReconnectTimer) {
    clearTimeout(detectionReconnectTimer)
    detectionReconnectTimer = null
  }
}

// ==================== WebSocket模式方法（原有逻辑，保留备用） ====================

const connectWebSocket = () => {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const token = localStorage.getItem('token') || ''
  const wsUrl = `${protocol}//${window.location.host}/ws/video/${props.deviceId}?token=${token}`

  ws = new WebSocket(wsUrl)

  ws.onmessage = (event) => {
    const data = event.data

    try {
      const json = JSON.parse(data)

      if (json.type === 'status') {
        streamStatus.value = json.data.status || 'unknown'
        fpsActual.value = json.data.fps_actual || 0
        emit('status-change', json.data)
        return
      }

      if (json.type === 'frame_with_detection') {
        frameUrl.value = 'data:image/jpeg;base64,' + json.frame
        const d = json.detections || []
        const pv = json.parking_violations || []
        const pz = json.parking_zones || []
        const cd = json.congestion || null
        const ae = json.anomalies || []
        detections.value = d
        parkingViolations.value = pv
        parkingZones.value = pz
        congestionData.value = cd
        anomalyEvents.value = ae

        if (streamStatus.value !== 'connected') {
          streamStatus.value = 'connected'
          emit('status-change', 'connected')
        }

        emit('detection-update', {
          detections: d, parkingViolations: pv,
          parkingZones: pz, congestion: cd, anomalies: ae
        })
        return
      }
    } catch (e) {
      // 不是JSON
    }

    // 纯Base64帧数据
    if (data && data.length > 100) {
      frameUrl.value = 'data:image/jpeg;base64,' + data
      if (streamStatus.value !== 'connected') {
        streamStatus.value = 'connected'
        emit('status-change', 'connected')
      }
      emit('frame-received', data)
    }
  }

  ws.onclose = () => {
    if (isStreaming.value) {
      reconnectTimer = setTimeout(() => connectWebSocket(), 3000)
    }
  }

  ws.onerror = () => {
    streamStatus.value = 'error'
  }
}

const disconnectWebSocket = () => {
  if (ws) {
    ws.close()
    ws = null
  }
  if (reconnectTimer) {
    clearTimeout(reconnectTimer)
    reconnectTimer = null
  }
}

// ==================== 统一接口 ====================

const start = async (skipBackendStart = false) => {
  if (isStreaming.value) return

  if (props.mode === 'flv') {
    // FLV模式：前端直接拉流 + 后端只做AI推理
    if (!props.flvUrl) {
      console.error('FLV模式需要提供flvUrl')
      return
    }
    // 启动后端AI推理（后端RTSP拉流只用于AI处理，不再转发视频帧）
    if (!skipBackendStart) {
      try {
        await streamAPI.start(props.deviceId)
      } catch (e) {
        console.warn('启动后端AI推理失败，仅播放视频流:', e.message)
      }
    }
    // FLV播放器通过watch flvUrl自动初始化
    if (flvPlayerRef.value && props.flvUrl) {
      flvPlayerRef.value.initPlayer(props.flvUrl)
    }
    isStreaming.value = true
    streamStatus.value = 'connecting'
    emit('status-change', 'connecting')
    // 连接检测数据WebSocket
    connectDetectionWs()
  } else {
    // WebSocket模式：原有逻辑
    try {
      if (!skipBackendStart) {
        await streamAPI.start(props.deviceId)
      }
      connectWebSocket()
      isStreaming.value = true
      streamStatus.value = 'connecting'
      emit('status-change', 'connecting')
    } catch (error) {
      streamStatus.value = 'error'
      emit('status-change', 'error')
      throw error
    }
  }
}

const stop = async () => {
  try {
    if (props.mode === 'flv') {
      // FLV模式
      if (flvPlayerRef.value) {
        flvPlayerRef.value.destroyPlayer()
      }
      disconnectDetectionWs()
    } else {
      // WebSocket模式
      disconnectWebSocket()
    }
    await streamAPI.stop(props.deviceId)
    isStreaming.value = false
    frameUrl.value = ''
    streamStatus.value = 'stopped'
    fpsActual.value = 0
    detections.value = []
    parkingViolations.value = []
    parkingZones.value = []
    congestionData.value = null
    anomalyEvents.value = []
    emit('status-change', 'stopped')
  } catch (error) {
    console.error('停止视频流失败:', error)
  }
}

watch(() => props.deviceId, async (newId, oldId) => {
  if (oldId && isStreaming.value) {
    await stop()
    if (newId) await start()
  }
})

if (props.autoStart) {
  start()
}

onUnmounted(() => {
  disconnectWebSocket()
  disconnectDetectionWs()
  if (flvPlayerRef.value) {
    flvPlayerRef.value.destroyPlayer()
  }
})

defineExpose({
  start, stop, isStreaming, streamStatus,
  detections, parkingViolations, parkingZones, congestionData, anomalyEvents
})
</script>

<style scoped>
.video-container {
  width: 100%;
  background: #000;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
  overflow: hidden;
}

.video-frame {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

.video-placeholder {
  text-align: center;
  color: #999;
}

.video-placeholder p {
  margin: 10px 0 0 0;
  font-size: 14px;
}

.detection-overlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

.detection-box {
  position: absolute;
  border: 2px solid #00ff00;
  background: rgba(0, 255, 0, 0.08);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.det-label {
  color: #00ff00;
  font-size: 12px;
  font-weight: bold;
  background: rgba(0, 0, 0, 0.6);
  padding: 1px 4px;
  border-radius: 2px;
}

.det-conf {
  color: #00ff00;
  font-size: 10px;
}

.det-track {
  color: #ffaa00;
  font-size: 10px;
  background: rgba(0, 0, 0, 0.6);
  padding: 0 3px;
  border-radius: 2px;
}

.parking-overlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

.parking-marker {
  position: absolute;
  transform: translate(-50%, -100%);
}

.parking-icon {
  width: 24px;
  height: 24px;
  background: #f56c6c;
  color: #fff;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  font-size: 14px;
  animation: pulse 1s infinite;
}

.parking-info {
  color: #f56c6c;
  font-size: 10px;
  text-align: center;
  background: rgba(0, 0, 0, 0.6);
  padding: 1px 3px;
  border-radius: 2px;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.stream-info-overlay {
  position: absolute;
  top: 8px;
  left: 8px;
  display: flex;
  gap: 8px;
  z-index: 10;
}

.stream-info-overlay span {
  background: rgba(0, 0, 0, 0.6);
  color: #00ff00;
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 11px;
  font-family: monospace;
}

.det-count {
  color: #ffaa00 !important;
}
</style>
