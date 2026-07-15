<template>
  <div class="parking-monitor">
    <el-row :gutter="20">
      <el-col :span="16">
        <el-card>
          <template #header>
            <div class="card-header">
              <div class="header-title"><span class="title-dot"></span>禁停区域监控</div>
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
                <el-button
                  :type="isDrawing ? 'warning' : 'success'"
                  size="small"
                  @click="toggleDrawing"
                  :disabled="!isStreaming"
                >
                  {{ isDrawing ? '完成绘制' : '绘制禁停区' }}
                </el-button>
                <VideoUploadBtn :device-id="deviceId" :disabled="isStreaming" @uploaded="onVideoUploaded" />
              </div>
            </div>
          </template>
          <div class="video-wrapper" ref="videoWrapperRef">
            <VideoStream
              ref="videoRef"
              :device-id="deviceId"
              :height="450"
              :mode="playMode"
              :flv-url="currentFlvUrl"
              @status-change="onStatusChange"
              @detection-update="onDetectionUpdate"
            />
            <!-- 禁停区域叠加Canvas -->
            <canvas
              ref="zoneCanvasRef"
              class="zone-canvas"
              :class="{ 'drawing-mode': isDrawing }"
              @click="onCanvasClick"
              @dblclick="onCanvasDblClick"
              @mousemove="onCanvasMouseMove"
            />
            <!-- 绘制提示 -->
            <div v-if="isDrawing" class="drawing-hint">
              <span v-if="drawingPoints.length < 3">点击画面添加顶点（至少3个），双击完成绘制</span>
              <span v-else>双击完成绘制 | 已添加 {{ drawingPoints.length }} 个顶点</span>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card>
          <template #header>
            <div class="card-header">
              <span class="header-title"><span class="title-dot"></span>违停事件</span>
              <el-badge :value="violations.length" :type="violations.length > 0 ? 'danger' : 'info'" />
            </div>
          </template>
          <el-table :data="violations" max-height="260" v-if="violations.length > 0" size="small">
            <el-table-column prop="track_id" label="ID" width="60">
              <template #default="{ row }"><span class="mono">{{ row.track_id }}</span></template>
            </el-table-column>
            <el-table-column prop="label" label="类型" width="60" />
            <el-table-column prop="duration_seconds" label="停留" width="60">
              <template #default="{ row }"><span class="mono">{{ row.duration_seconds }}s</span></template>
            </el-table-column>
            <el-table-column label="状态">
              <template #default><el-tag type="danger" size="small" effect="dark">违停</el-tag></template>
            </el-table-column>
          </el-table>
          <el-empty v-else description="暂无违停事件" :image-size="50" />
        </el-card>

        <el-card style="margin-top:16px">
          <template #header>
            <div class="card-header">
              <span class="header-title"><span class="title-dot"></span>禁停区域</span>
              <el-badge :value="parkingZones.length" type="info" />
            </div>
          </template>
          <div v-if="parkingZones.length > 0">
            <div v-for="zone in parkingZones" :key="zone.zone_id" class="zone-item">
              <div class="zone-info">
                <span class="zone-color" :style="{ background: zone.color || '#FF0000' }"></span>
                <span class="zone-name">{{ zone.zone_name }}</span>
                <span class="zone-threshold">{{ zone.threshold_seconds }}s</span>
              </div>
              <el-button type="danger" size="small" text @click="deleteZone(zone.zone_id)">删除</el-button>
            </div>
          </div>
          <el-empty v-else description="暂未绘制禁停区域" :image-size="40" />
        </el-card>

        <el-card style="margin-top:16px">
          <template #header><span class="header-title"><span class="title-dot"></span>今日统计</span></template>
          <div class="stats-grid">
            <div class="stat-item">
              <span class="stat-value danger">{{ violations.length }}</span>
              <span class="stat-label">违停事件</span>
            </div>
            <div class="stat-item">
              <span class="stat-value">{{ trackCount }}</span>
              <span class="stat-label">监控车辆</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 保存区域对话框 -->
    <el-dialog v-model="showSaveDialog" title="保存禁停区域" width="400px">
      <el-form :model="zoneForm" label-width="80px">
        <el-form-item label="区域名称">
          <el-input v-model="zoneForm.zone_name" placeholder="如：人行横道、消防通道" />
        </el-form-item>
        <el-form-item label="违停阈值">
          <el-input-number v-model="zoneForm.threshold_seconds" :min="5" :max="300" :step="5" />
          <span style="margin-left:8px;color:#999">秒</span>
        </el-form-item>
        <el-form-item label="区域颜色">
          <el-color-picker v-model="zoneForm.color" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showSaveDialog = false">取消</el-button>
        <el-button type="primary" @click="saveZone">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { deviceAPI, parkingZoneAPI } from '@/api'
import VideoStream from '@/components/VideoStream.vue'
import VideoUploadBtn from '@/components/VideoUploadBtn.vue'

const videoRef = ref()
const videoWrapperRef = ref()
const zoneCanvasRef = ref()
const deviceId = ref(import.meta.env.VITE_DEFAULT_PARKING_DEVICE || 'camera_003')
const deviceList = ref([])
const isStreaming = ref(false)
const violations = ref([])
const trackCount = ref(0)
const playMode = ref('ws')
const currentFlvUrl = ref('')

// 禁停区域相关
const parkingZones = ref([])
const isDrawing = ref(false)
const drawingPoints = ref([]) // 当前绘制中的点 [{x, y}] 像素坐标
const mousePos = ref(null) // 鼠标当前位置
const showSaveDialog = ref(false)
const zoneForm = ref({
  zone_name: '',
  threshold_seconds: 30,
  color: '#FF0000'
})

const loadDevices = async () => {
  try {
    const res = await deviceAPI.getList()
    deviceList.value = res.data || []
    updateFlvUrl()
  } catch (error) { console.error('加载设备列表失败:', error) }
}

const loadParkingZones = async () => {
  try {
    const res = await parkingZoneAPI.getList({ camera_id: deviceId.value })
    parkingZones.value = res.data || []
    nextTick(() => renderZones())
  } catch (error) { console.error('加载禁停区域失败:', error) }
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
  if (isStreaming.value) { await videoRef.value.stop(); isStreaming.value = false; isDrawing.value = false; drawingPoints.value = [] }
  else { updateFlvUrl(); await videoRef.value.start(); isStreaming.value = true }
}

const onStatusChange = (status) => {
  if (status === 'error') ElMessage.warning('视频流连接失败')
  if (status === 'connected') loadParkingZones()
}
const onDetectionUpdate = (data) => {
  violations.value = data.parkingViolations || []
  trackCount.value = (data.detections || []).length
  // 如果后端推送了禁停区域数据，更新本地
  if (data.parkingZones && data.parkingZones.length > 0) {
    parkingZones.value = data.parkingZones
  }
  nextTick(() => renderZones())
}
const onVideoUploaded = async (data) => {
  playMode.value = 'ws'
  try {
    await videoRef.value.start(true)
    isStreaming.value = true
  } catch (e) {
    ElMessage.error('启动视频流失败')
  }
}

// ==================== 禁停区域绘制 ====================

const toggleDrawing = () => {
  if (isDrawing.value) {
    // 完成绘制
    if (drawingPoints.value.length >= 3) {
      showSaveDialog.value = true
      zoneForm.value.zone_name = `禁停区域${parkingZones.value.length + 1}`
    } else {
      ElMessage.warning('至少需要3个顶点')
      drawingPoints.value = []
    }
    isDrawing.value = false
  } else {
    // 开始绘制
    isDrawing.value = true
    drawingPoints.value = []
    ElMessage.info('点击画面添加顶点，双击完成绘制')
  }
}

const onCanvasClick = (e) => {
  if (!isDrawing.value) return
  const canvas = zoneCanvasRef.value
  if (!canvas) return
  const rect = canvas.getBoundingClientRect()
  const x = e.clientX - rect.left
  const y = e.clientY - rect.top
  drawingPoints.value.push({ x, y })
  renderZones()
}

const onCanvasDblClick = (e) => {
  if (!isDrawing.value) return
  if (drawingPoints.value.length >= 3) {
    isDrawing.value = false
    showSaveDialog.value = true
    zoneForm.value.zone_name = `禁停区域${parkingZones.value.length + 1}`
  }
}

const onCanvasMouseMove = (e) => {
  if (!isDrawing.value) return
  const canvas = zoneCanvasRef.value
  if (!canvas) return
  const rect = canvas.getBoundingClientRect()
  mousePos.value = { x: e.clientX - rect.left, y: e.clientY - rect.top }
  renderZones()
}

const saveZone = async () => {
  if (!zoneForm.value.zone_name) {
    ElMessage.warning('请输入区域名称')
    return
  }

  const canvas = zoneCanvasRef.value
  if (!canvas) return

  // 将像素坐标转换为0~1比例值
  const polygon = drawingPoints.value.map(p => [
    parseFloat((p.x / canvas.width).toFixed(4)),
    parseFloat((p.y / canvas.height).toFixed(4))
  ])

  try {
    await parkingZoneAPI.create({
      zone_name: zoneForm.value.zone_name,
      camera_id: deviceId.value,
      polygon,
      color: zoneForm.value.color,
      threshold_seconds: zoneForm.value.threshold_seconds
    })
    ElMessage.success('禁停区域已保存')
    showSaveDialog.value = false
    drawingPoints.value = []
    loadParkingZones()
  } catch (error) {
    ElMessage.error('保存失败: ' + (error.message || '未知错误'))
  }
}

const deleteZone = async (zoneId) => {
  try {
    await ElMessageBox.confirm('确定删除该禁停区域？', '提示', { type: 'warning' })
    await parkingZoneAPI.delete(zoneId)
    ElMessage.success('已删除')
    loadParkingZones()
  } catch (e) { /* 取消 */ }
}

// ==================== Canvas渲染 ====================

const renderZones = () => {
  const canvas = zoneCanvasRef.value
  if (!canvas) return

  const wrapper = videoWrapperRef.value
  if (!wrapper) return

  // 同步Canvas尺寸与视频容器
  const containerEl = wrapper.querySelector('.video-container')
  if (containerEl) {
    canvas.width = containerEl.offsetWidth
    canvas.height = containerEl.offsetHeight
  }

  const ctx = canvas.getContext('2d')
  ctx.clearRect(0, 0, canvas.width, canvas.height)

  // 绘制已保存的禁停区域
  for (const zone of parkingZones.value) {
    const polygon = zone.polygon
    if (!polygon || polygon.length < 3) continue

    ctx.beginPath()
    const firstPt = polygon[0]
    ctx.moveTo(firstPt[0] * canvas.width, firstPt[1] * canvas.height)
    for (let i = 1; i < polygon.length; i++) {
      ctx.lineTo(polygon[i][0] * canvas.width, polygon[i][1] * canvas.height)
    }
    ctx.closePath()

    // 半透明填充
    const color = zone.color || '#FF0000'
    ctx.fillStyle = color + '30' // 30 = 约19%透明度
    ctx.fill()

    // 边框
    ctx.strokeStyle = color
    ctx.lineWidth = 2
    ctx.setLineDash([6, 3])
    ctx.stroke()
    ctx.setLineDash([])

    // 区域名称标签
    const cx = polygon.reduce((s, p) => s + p[0], 0) / polygon.length * canvas.width
    const cy = polygon.reduce((s, p) => s + p[1], 0) / polygon.length * canvas.height
    ctx.font = '12px sans-serif'
    ctx.fillStyle = color
    ctx.textAlign = 'center'
    ctx.fillText(zone.zone_name, cx, cy)
  }

  // 绘制正在绘制中的多边形
  if (isDrawing.value && drawingPoints.value.length > 0) {
    ctx.beginPath()
    ctx.moveTo(drawingPoints.value[0].x, drawingPoints.value[0].y)
    for (let i = 1; i < drawingPoints.value.length; i++) {
      ctx.lineTo(drawingPoints.value[i].x, drawingPoints.value[i].y)
    }
    // 鼠标跟随线
    if (mousePos.value) {
      ctx.lineTo(mousePos.value.x, mousePos.value.y)
    }
    ctx.strokeStyle = '#00FF00'
    ctx.lineWidth = 2
    ctx.setLineDash([4, 4])
    ctx.stroke()
    ctx.setLineDash([])

    // 绘制顶点
    for (const pt of drawingPoints.value) {
      ctx.beginPath()
      ctx.arc(pt.x, pt.y, 4, 0, Math.PI * 2)
      ctx.fillStyle = '#00FF00'
      ctx.fill()
    }
  }
}

// 监听设备切换
watch(deviceId, () => {
  updateFlvUrl()
  loadParkingZones()
})

onMounted(() => {
  loadDevices()
  loadParkingZones()
})
</script>

<style scoped>
.card-header { display: flex; justify-content: space-between; align-items: center; }
.header-title { display: flex; align-items: center; gap: 8px; font-weight: 600; font-size: 14px; color: var(--text-primary); }
.title-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--accent-primary); }
.header-actions { display: flex; align-items: center; gap: 8px; }
.mono { font-family: 'JetBrains Mono', monospace; }

.video-wrapper { position: relative; }

.zone-canvas {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 20;
}

.zone-canvas.drawing-mode {
  pointer-events: auto;
  cursor: crosshair;
}

.drawing-hint {
  position: absolute;
  bottom: 8px;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(0, 0, 0, 0.7);
  color: #00FF00;
  padding: 4px 12px;
  border-radius: 4px;
  font-size: 12px;
  z-index: 25;
  white-space: nowrap;
}

.stats-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.stat-item { text-align: center; padding: 12px; background: var(--bg-elevated); border-radius: var(--radius-sm); border: 1px solid var(--border-primary); }
.stat-value { display: block; font-size: 28px; font-weight: 700; font-family: 'JetBrains Mono', monospace; color: var(--text-primary); }
.stat-value.danger { color: var(--accent-danger); }
.stat-label { display: block; font-size: 11px; color: var(--text-tertiary); margin-top: 4px; text-transform: uppercase; letter-spacing: 0.5px; }

.zone-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid var(--border-primary);
}
.zone-item:last-child { border-bottom: none; }
.zone-info { display: flex; align-items: center; gap: 8px; }
.zone-color { width: 12px; height: 12px; border-radius: 2px; }
.zone-name { font-size: 13px; color: var(--text-primary); }
.zone-threshold { font-size: 11px; color: var(--text-tertiary); font-family: 'JetBrains Mono', monospace; }
</style>
