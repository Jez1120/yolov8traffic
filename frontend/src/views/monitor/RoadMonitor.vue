<template>
  <div class="road-monitor">
    <el-row :gutter="20">
      <el-col :span="16">
        <el-card>
          <template #header>
            <div class="card-header">
              <div class="header-title"><span class="title-dot"></span>道路监控</div>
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
        <el-card>
          <template #header>
            <div class="card-header">
              <span class="header-title"><span class="title-dot"></span>道路异常事件</span>
              <el-badge :value="anomalies.length" :type="anomalies.length > 0 ? 'danger' : 'info'" />
            </div>
          </template>
          <el-table :data="anomalies" max-height="260" v-if="anomalies.length > 0" size="small">
            <el-table-column prop="anomaly_type_label" label="类型" width="100" />
            <el-table-column label="受影响车道" width="100">
              <template #default="{ row }">
                <el-tag v-if="row.affected_lane_desc" size="small" type="warning">{{ row.affected_lane_desc }}</el-tag>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column prop="confidence" label="置信度" width="70">
              <template #default="{ row }"><span class="mono">{{ (row.confidence * 100).toFixed(0) }}%</span></template>
            </el-table-column>
            <el-table-column label="时间">
              <template #default="{ row }">{{ formatTime(row.detect_time) }}</template>
            </el-table-column>
          </el-table>
          <el-empty v-else description="暂无异常事件" :image-size="50" />
        </el-card>

        <el-card style="margin-top:16px">
          <template #header><span class="header-title"><span class="title-dot"></span>今日统计</span></template>
          <div class="stats-grid">
            <div class="stat-item">
              <span class="stat-value danger">{{ anomalies.length }}</span>
              <span class="stat-label">异常事件</span>
            </div>
            <div class="stat-item">
              <span class="stat-value">{{ trackCount }}</span>
              <span class="stat-label">检测车辆</span>
            </div>
          </div>
        </el-card>

        <el-card style="margin-top:16px">
          <template #header><span class="header-title"><span class="title-dot"></span>异常类型</span></template>
          <div class="anomaly-tags">
            <el-tag v-for="(label, type) in anomalyLabels" :key="type" size="small" effect="plain" style="margin:2px">{{ label }}</el-tag>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { deviceAPI } from '@/api'
import VideoStream from '@/components/VideoStream.vue'
import VideoUploadBtn from '@/components/VideoUploadBtn.vue'

const videoRef = ref()
const deviceId = ref(import.meta.env.VITE_DEFAULT_ANOMALY_DEVICE || 'camera_004')
const deviceList = ref([])
const isStreaming = ref(false)
const anomalies = ref([])
const trackCount = ref(0)
const playMode = ref('ws')
const currentFlvUrl = ref('')

const anomalyLabels = {
  pedestrian: '行人闯入', non_vehicle: '非机动车闯入', obstacle: '路面障碍物',
  animal: '动物闯入', debris: '散落物', stalled_vehicle: '故障/停滞车辆',
  fallen_object: '掉落物品', unknown_object: '不明物体', background_anomaly: '路面异常物体'
}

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
const onDetectionUpdate = (data) => {
  anomalies.value = data.anomalies || []
  trackCount.value = (data.detections || []).length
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

const formatTime = (time) => { if (!time) return '-'; return new Date(time).toLocaleTimeString() }

onMounted(() => { loadDevices() })
</script>

<style scoped>
.card-header { display: flex; justify-content: space-between; align-items: center; }
.header-title { display: flex; align-items: center; gap: 8px; font-weight: 600; font-size: 14px; color: var(--text-primary); }
.title-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--accent-primary); }
.header-actions { display: flex; align-items: center; gap: 8px; }
.mono { font-family: 'JetBrains Mono', monospace; }

.stats-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.stat-item { text-align: center; padding: 12px; background: var(--bg-elevated); border-radius: var(--radius-sm); border: 1px solid var(--border-primary); }
.stat-value { display: block; font-size: 28px; font-weight: 700; font-family: 'JetBrains Mono', monospace; color: var(--text-primary); }
.stat-value.danger { color: var(--accent-danger); }
.stat-label { display: block; font-size: 11px; color: var(--text-tertiary); margin-top: 4px; text-transform: uppercase; letter-spacing: 0.5px; }

.anomaly-tags { display: flex; flex-wrap: wrap; gap: 4px; }
</style>
