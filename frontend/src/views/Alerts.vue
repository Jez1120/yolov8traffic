<template>
  <div class="alerts-page">
    <div class="stats-row">
      <div class="stat-card"><div class="stat-icon amber"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg></div><div class="stat-content"><span class="stat-value">{{ stats.total }}</span><span class="stat-label">今日告警</span></div></div>
      <div class="stat-card"><div class="stat-icon red"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg></div><div class="stat-content"><span class="stat-value">{{ stats.pending }}</span><span class="stat-label">待处理</span></div></div>
      <div class="stat-card"><div class="stat-icon green"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg></div><div class="stat-content"><span class="stat-value">{{ stats.confirmed }}</span><span class="stat-label">已确认</span></div></div>
      <div class="stat-card"><div class="stat-icon gray"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg></div><div class="stat-content"><span class="stat-value">{{ stats.ignored }}</span><span class="stat-label">已忽略</span></div></div>
    </div>

    <el-card>
      <template #header>
        <div class="card-header">
          <span class="header-title"><span class="title-dot"></span>告警列表</span>
          <div class="header-actions">
            <el-select v-model="searchForm.status" placeholder="状态" clearable size="small" style="width:100px" @change="loadAlerts">
              <el-option label="待处理" value="pending" /><el-option label="已确认" value="confirmed" /><el-option label="已忽略" value="ignored" />
            </el-select>
            <el-select v-model="searchForm.alert_type" placeholder="类型" clearable size="small" style="width:100px" @change="loadAlerts">
              <el-option label="违停" value="parking" /><el-option label="异常" value="anomaly" />
            </el-select>
          </div>
        </div>
      </template>
      <el-table :data="paginatedAlerts" v-loading="loading" size="small">
        <el-table-column prop="id" label="ID" width="50" />
        <el-table-column prop="alert_type_label" label="类型" width="100">
          <template #default="{ row }"><el-tag :type="row.alert_type === 'parking' ? 'warning' : 'danger'" size="small" effect="dark">{{ row.alert_type_label || row.alert_type }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="camera_id" label="摄像头" width="100" />
        <el-table-column prop="plate_number" label="车牌号" width="90"><template #default="{ row }"><span class="mono">{{ row.plate_number || '-' }}</span></template></el-table-column>
        <el-table-column prop="alert_time" label="时间" width="150"><template #default="{ row }"><span class="mono-sm">{{ formatTime(row.alert_time) }}</span></template></el-table-column>
        <el-table-column prop="alert_level" label="级别" width="70">
          <template #default="{ row }"><el-tag :type="getLevelType(row.alert_level)" size="small" effect="plain">{{ getLevelText(row.alert_level) }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="description" label="描述" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="70">
          <template #default="{ row }"><el-tag :type="getStatusType(row.status)" size="small" effect="dark">{{ getStatusText(row.status) }}</el-tag></template>
        </el-table-column>
        <el-table-column label="操作" fixed="right" width="130">
          <template #default="{ row }">
            <el-button v-if="row.status === 'pending'" link type="success" size="small" @click="handleConfirm(row, 'confirm')">确认</el-button>
            <el-button v-if="row.status === 'pending'" link type="warning" size="small" @click="handleConfirm(row, 'ignore')">忽略</el-button>
            <el-button link type="primary" size="small" @click="handleView(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="alerts.length"
          layout="total, sizes, prev, pager, next, jumper"
          size="small"
        />
      </div>
    </el-card>

    <el-dialog v-model="detailVisible" title="告警详情" width="560px">
      <el-descriptions :column="2" border size="small" v-if="currentAlert">
        <el-descriptions-item label="告警ID">{{ currentAlert.id }}</el-descriptions-item>
        <el-descriptions-item label="类型">{{ currentAlert.alert_type_label }}</el-descriptions-item>
        <el-descriptions-item label="摄像头">{{ currentAlert.camera_id }}</el-descriptions-item>
        <el-descriptions-item label="车牌号">{{ currentAlert.plate_number || '-' }}</el-descriptions-item>
        <el-descriptions-item label="时间">{{ formatTime(currentAlert.alert_time) }}</el-descriptions-item>
        <el-descriptions-item label="级别">{{ getLevelText(currentAlert.alert_level) }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ getStatusText(currentAlert.status) }}</el-descriptions-item>
        <el-descriptions-item label="确认人">{{ currentAlert.confirmed_by || '-' }}</el-descriptions-item>
        <el-descriptions-item label="描述" :span="2">{{ currentAlert.description || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getAlerts, confirmAlert, getAlertStats } from '@/api/alerts'

const loading = ref(false)
const alerts = ref([])
const stats = ref({ total: 0, pending: 0, confirmed: 0, ignored: 0 })
const detailVisible = ref(false)
const currentAlert = ref(null)
const searchForm = reactive({ status: '', alert_type: '' })
const pagination = reactive({ page: 1, pageSize: 20 })

const paginatedAlerts = computed(() => {
  const start = (pagination.page - 1) * pagination.pageSize
  return alerts.value.slice(start, start + pagination.pageSize)
})

const loadAlerts = async () => {
  loading.value = true
  try { const res = await getAlerts(searchForm); alerts.value = res.data || [] } catch (e) { ElMessage.error('加载告警列表失败') }
  finally { loading.value = false }
}

const loadStats = async () => {
  try { const res = await getAlertStats(); stats.value = res.data } catch (e) { console.error(e) }
}

const handleConfirm = async (row, action) => {
  try {
    const user = JSON.parse(localStorage.getItem('user') || '{}')
    await confirmAlert(row.id, { action, operator: user.username || 'admin' })
    ElMessage.success(action === 'confirm' ? '已确认' : '已忽略')
    loadAlerts(); loadStats()
  } catch (e) { ElMessage.error('操作失败') }
}

const handleView = (row) => { currentAlert.value = row; detailVisible.value = true }
const formatTime = (t) => { if (!t) return '-'; return new Date(t).toLocaleString() }
const getStatusType = (s) => ({ pending: 'warning', confirmed: 'success', ignored: 'info' }[s] || 'info')
const getStatusText = (s) => ({ pending: '待处理', confirmed: '已确认', ignored: '已忽略' }[s] || s)
const getLevelType = (l) => ({ 1: 'info', 2: 'warning', 3: 'danger' }[l] || 'info')
const getLevelText = (l) => ({ 1: '一般', 2: '重要', 3: '紧急' }[l] || '一般')

onMounted(() => { loadAlerts(); loadStats() })
</script>

<style scoped>
.stats-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 20px; }
.stat-card { display: flex; align-items: center; gap: 14px; padding: 18px 20px; background: var(--bg-card); border: 1px solid var(--border-primary); border-radius: var(--radius-md); }
.stat-card .stat-icon { width: 40px; height: 40px; border-radius: var(--radius-sm); display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.stat-icon.amber { color: #f59e0b; background: rgba(245, 158, 11, 0.1); }
.stat-icon.red { color: #ef4444; background: rgba(239, 68, 68, 0.1); }
.stat-icon.green { color: #22c55e; background: rgba(34, 197, 94, 0.1); }
.stat-icon.gray { color: #6b7280; background: rgba(107, 114, 128, 0.1); }
.stat-content { display: flex; flex-direction: column; }
.stat-value { font-size: 24px; font-weight: 700; font-family: 'JetBrains Mono', monospace; color: var(--text-primary); line-height: 1.2; }
.stat-label { font-size: 11px; color: var(--text-tertiary); margin-top: 2px; text-transform: uppercase; letter-spacing: 0.5px; }

.card-header { display: flex; justify-content: space-between; align-items: center; }
.header-title { display: flex; align-items: center; gap: 8px; font-weight: 600; font-size: 14px; color: var(--text-primary); }
.title-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--accent-primary); }
.header-actions { display: flex; gap: 8px; }
.mono { font-family: 'JetBrains Mono', monospace; font-weight: 500; }
.mono-sm { font-size: 12px; font-family: 'JetBrains Mono', monospace; color: var(--text-secondary); }
.pagination-wrapper { display: flex; justify-content: flex-end; margin-top: 16px; }
</style>
