<template>
  <div class="system-page">
    <el-tabs v-model="activeTab">
      <el-tab-pane label="系统配置" name="config">
        <el-card>
          <template #header><span class="header-title"><span class="title-dot"></span>系统配置</span></template>
          <el-table :data="configs" v-loading="configLoading" size="small">
            <el-table-column prop="config_key" label="配置键" width="220"><template #default="{ row }"><span class="mono">{{ row.config_key }}</span></template></el-table-column>
            <el-table-column prop="config_value" label="配置值" width="200">
              <template #default="{ row }">
                <el-input v-if="row.editing" v-model="row.newValue" size="small" />
                <span v-else class="mono">{{ row.config_value }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="config_type" label="类型" width="80" />
            <el-table-column prop="config_group" label="分组" width="80" />
            <el-table-column prop="description" label="描述" />
            <el-table-column label="操作" width="120">
              <template #default="{ row }">
                <el-button v-if="!row.editing && row.is_editable" link type="primary" size="small" @click="row.editing = true; row.newValue = row.config_value">编辑</el-button>
                <el-tag v-else-if="!row.is_editable" type="info" size="small" effect="plain">只读</el-tag>
                <template v-if="row.editing">
                  <el-button link type="success" size="small" @click="handleSaveConfig(row)">保存</el-button>
                  <el-button link size="small" @click="row.editing = false">取消</el-button>
                </template>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="模型管理" name="model">
        <el-card>
          <template #header>
            <div class="card-header">
              <span class="header-title"><span class="title-dot"></span>AI模型管理</span>
              <el-button type="primary" size="small" @click="handleRefreshModels" :loading="modelLoading">刷新</el-button>
            </div>
          </template>
          <el-table :data="models" v-loading="modelLoading" size="small">
            <el-table-column prop="model_id" label="模型ID" width="150"><template #default="{ row }"><span class="mono">{{ row.model_id }}</span></template></el-table-column>
            <el-table-column prop="model_name" label="模型名称" width="200" />
            <el-table-column prop="model_type" label="类型" width="130"><template #default="{ row }"><el-tag size="small" effect="plain">{{ row.model_type }}</el-tag></template></el-table-column>
            <el-table-column prop="version" label="版本" width="80" />
            <el-table-column prop="file_size_mb" label="大小" width="80"><template #default="{ row }"><span class="mono">{{ row.file_size_mb }}MB</span></template></el-table-column>
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <div class="status-cell">
                  <span class="status-dot" :class="getStatusClass(row)"></span>
                  <span>{{ getStatusLabel(row) }}</span>
                </div>
              </template>
            </el-table-column>
            <el-table-column prop="description" label="描述" show-overflow-tooltip />
            <el-table-column label="操作" fixed="right" width="160">
              <template #default="{ row }">
                <template v-if="row.is_active">
                  <el-button type="danger" size="small" @click="handleDeactivateModel(row)" :loading="row._deactivating">停用</el-button>
                </template>
                <template v-else-if="row.status === 'available'">
                  <el-button type="primary" size="small" @click="handleActivateModel(row)" :loading="row._activating">激活</el-button>
                </template>
                <template v-else-if="row.status === 'not_found'">
                  <el-tag type="info" size="small" effect="plain">文件缺失</el-tag>
                </template>
                <template v-else-if="row.status === 'load_failed'">
                  <el-button type="warning" size="small" @click="handleActivateModel(row)" :loading="row._activating">重试</el-button>
                </template>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="系统状态" name="status">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-card>
              <template #header><span class="header-title"><span class="title-dot"></span>系统资源</span></template>
              <div class="resource-list">
                <div class="resource-item">
                  <span class="res-label">CPU使用率</span>
                  <el-progress :percentage="systemStatus.cpu_usage || 0" :color="getProgressColor(systemStatus.cpu_usage)" :stroke-width="10" />
                </div>
                <div class="resource-item">
                  <span class="res-label">内存使用率</span>
                  <el-progress :percentage="systemStatus.memory_usage || 0" :color="getProgressColor(systemStatus.memory_usage)" :stroke-width="10" />
                </div>
                <div class="resource-item">
                  <span class="res-label">磁盘使用率</span>
                  <el-progress :percentage="systemStatus.disk_usage || 0" :color="getProgressColor(systemStatus.disk_usage)" :stroke-width="10" />
                </div>
              </div>
            </el-card>
          </el-col>
          <el-col :span="12">
            <el-card>
              <template #header><span class="header-title"><span class="title-dot"></span>流处理状态</span></template>
              <div class="stream-stats">
                <div class="stream-row"><span class="stream-label">输入帧率</span><span class="stream-value mono">{{ systemStatus.fps_in || 0 }} FPS</span></div>
                <div class="stream-row"><span class="stream-label">AI处理帧率</span><span class="stream-value mono">{{ systemStatus.fps_ai || 0 }} FPS</span></div>
                <div class="stream-row"><span class="stream-label">丢帧率</span><span class="stream-value mono">{{ (systemStatus.drop_rate_percent || 0).toFixed(2) }}%</span></div>
              </div>
            </el-card>
          </el-col>
        </el-row>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getModels, activateModel, deactivateModel, refreshModels } from '@/api/models'
import request from '@/api/request'

const activeTab = ref('config')
const configLoading = ref(false)
const modelLoading = ref(false)
const configs = ref([])
const models = ref([])
const systemStatus = ref({})
let statusTimer = null

// 加载系统配置（从后端API获取）
const loadConfigs = async () => {
  configLoading.value = true
  try {
    const res = await request({ url: '/configs/', method: 'get' })
    configs.value = (res.data || []).map(c => ({
      ...c,
      editing: false,
      newValue: c.config_value
    }))
  } catch (e) {
    ElMessage.error('加载系统配置失败')
  } finally {
    configLoading.value = false
  }
}

// 保存配置（调用后端API持久化）
const handleSaveConfig = async (row) => {
  try {
    const user = JSON.parse(localStorage.getItem('user') || '{}')
    await request({
      url: '/configs/',
      method: 'put',
      data: {
        config_key: row.config_key,
        config_value: row.newValue,
        operator: user.username || 'admin'
      }
    })
    row.config_value = row.newValue
    row.editing = false
    ElMessage.success('配置已更新')
  } catch (e) {
    ElMessage.error('配置更新失败')
  }
}

// 加载系统状态（从后端API获取）
const loadSystemStatus = async () => {
  try {
    const res = await request({ url: '/configs/system/status', method: 'get' })
    if (res.data) {
      systemStatus.value = res.data
    }
  } catch (e) {
    // 系统状态获取失败时使用psutil本地数据作为回退
    try {
      const fallbackRes = await request({ url: '/configs/system/monitor', method: 'get' })
      if (fallbackRes.data) {
        systemStatus.value = fallbackRes.data
      }
    } catch (e2) {
      // 静默失败
    }
  }
}

const loadModels = async () => {
  modelLoading.value = true
  try {
    const res = await getModels()
    models.value = (res.data || []).map(m => ({
      ...m,
      _activating: false,
      _deactivating: false
    }))
  } catch (e) {
    ElMessage.error('加载模型列表失败')
  } finally { modelLoading.value = false }
}

const getStatusClass = (row) => {
  if (row.is_active) return 'active'
  if (row.status === 'not_found') return 'error'
  if (row.status === 'load_failed') return 'warning'
  return 'inactive'
}

const getStatusLabel = (row) => {
  if (row.is_active) return '已激活'
  if (row.status === 'not_found') return '文件缺失'
  if (row.status === 'load_failed') return '加载失败'
  if (row.status === 'available') return '可用'
  return row.status
}

const handleActivateModel = (row) => {
  const msg = '确定要激活模型 "' + row.model_name + '" 吗？激活后将加载到显存。'
  ElMessageBox.confirm(msg, '激活模型', {
    type: 'warning', confirmButtonText: '确定激活', cancelButtonText: '取消'
  }).then(async () => {
    row._activating = true
    try {
      const res = await activateModel(row.model_type)
      ElMessage.success(res.message || '模型激活成功')
      models.value = (res.data || []).map(m => ({ ...m, _activating: false, _deactivating: false }))
    } catch (e) {
      const detail = e.response && e.response.data && e.response.data.detail
      ElMessage.error(detail || '模型激活失败')
    } finally {
      row._activating = false
    }
  }).catch(() => {})
}

const handleDeactivateModel = (row) => {
  const msg = '确定要停用模型 "' + row.model_name + '" 吗？停用后将释放显存，相关推理功能将不可用。'
  ElMessageBox.confirm(msg, '停用模型', {
    type: 'warning', confirmButtonText: '确定停用', cancelButtonText: '取消'
  }).then(async () => {
    row._deactivating = true
    try {
      const res = await deactivateModel(row.model_type)
      ElMessage.success(res.message || '模型已停用')
      models.value = (res.data || []).map(m => ({ ...m, _activating: false, _deactivating: false }))
    } catch (e) {
      const detail = e.response && e.response.data && e.response.data.detail
      ElMessage.error(detail || '模型停用失败')
    } finally {
      row._deactivating = false
    }
  }).catch(() => {})
}

const handleRefreshModels = async () => {
  modelLoading.value = true
  try {
    const res = await refreshModels()
    models.value = (res.data || []).map(m => ({ ...m, _activating: false, _deactivating: false }))
    ElMessage.success(res.message || '模型列表已刷新')
  } catch (e) {
    ElMessage.error('刷新模型列表失败')
  } finally { modelLoading.value = false }
}

const getProgressColor = (p) => {
  if (p < 50) return '#22c55e'
  if (p < 80) return '#f59e0b'
  return '#ef4444'
}

onMounted(() => {
  loadConfigs()
  loadModels()
  loadSystemStatus()
  // 每10秒刷新系统状态
  statusTimer = setInterval(loadSystemStatus, 10000)
})

onUnmounted(() => {
  if (statusTimer) {
    clearInterval(statusTimer)
    statusTimer = null
  }
})
</script>

<style scoped>
.card-header { display: flex; justify-content: space-between; align-items: center; }
.header-title { display: flex; align-items: center; gap: 8px; font-weight: 600; font-size: 14px; color: var(--text-primary); }
.title-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--accent-primary); }
.mono { font-family: 'JetBrains Mono', monospace; font-weight: 500; }

.status-cell { display: flex; align-items: center; gap: 6px; }
.status-dot { width: 6px; height: 6px; border-radius: 50%; }
.status-dot.active { background: var(--accent-success); box-shadow: 0 0 6px rgba(34, 197, 94, 0.5); }
.status-dot.inactive { background: var(--text-tertiary); }
.status-dot.error { background: #ef4444; }
.status-dot.warning { background: #f59e0b; }

.resource-list { display: flex; flex-direction: column; gap: 20px; }
.resource-item { display: flex; flex-direction: column; gap: 6px; }
.res-label { font-size: 12px; color: var(--text-tertiary); font-weight: 500; }

.stream-stats { display: flex; flex-direction: column; gap: 12px; }
.stream-row { display: flex; justify-content: space-between; align-items: center; padding: 8px 0; border-bottom: 1px solid var(--border-primary); }
.stream-row:last-child { border-bottom: none; }
.stream-label { font-size: 13px; color: var(--text-tertiary); }
.stream-value { font-size: 14px; color: var(--text-primary); font-weight: 600; }
</style>