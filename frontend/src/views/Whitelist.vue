<template>
  <div class="whitelist-page">
    <!-- 统计卡片 -->
    <div class="stats-row">
      <div class="stat-card">
        <div class="stat-icon"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/></svg></div>
        <div class="stat-content"><span class="stat-value">{{ stats.total }}</span><span class="stat-label">白名单总数</span></div>
      </div>
      <div class="stat-card success">
        <div class="stat-icon"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg></div>
        <div class="stat-content"><span class="stat-value">{{ stats.active }}</span><span class="stat-label">有效车辆</span></div>
      </div>
      <div class="stat-card accent">
        <div class="stat-icon"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg></div>
        <div class="stat-content"><span class="stat-value">{{ stats.valid_now }}</span><span class="stat-label">当前有效期内</span></div>
      </div>
      <div class="stat-card danger">
        <div class="stat-icon"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg></div>
        <div class="stat-content"><span class="stat-value">{{ stats.expired }}</span><span class="stat-label">已过期</span></div>
      </div>
    </div>

    <el-card>
      <template #header>
        <div class="card-header">
          <span class="header-title"><span class="title-dot"></span>白名单管理</span>
          <div class="header-actions">
            <el-button type="primary" size="small" @click="handleAdd">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="margin-right:4px;vertical-align:middle"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
              添加车辆
            </el-button>
          </div>
        </div>
      </template>

      <div class="search-bar">
        <el-input v-model="searchForm.plate_number" placeholder="搜索车牌号" clearable size="small" style="width:200px" @keyup.enter="loadWhitelist" />
        <el-select v-model="searchForm.status" placeholder="状态筛选" clearable size="small" style="width:120px" @change="loadWhitelist">
          <el-option label="有效" :value="1" />
          <el-option label="无效" :value="0" />
        </el-select>
        <el-button size="small" @click="loadWhitelist">搜索</el-button>
        <el-button size="small" @click="resetSearch">重置</el-button>
      </div>

      <el-table :data="paginatedWhitelist" v-loading="loading" size="small">
        <el-table-column prop="id" label="ID" width="50" />
        <el-table-column prop="plate_number" label="车牌号" width="110">
          <template #default="{ row }"><span class="plate-text">{{ row.plate_number }}</span></template>
        </el-table-column>
        <el-table-column prop="owner_name" label="车主" width="80" />
        <el-table-column prop="owner_phone" label="电话" width="120" />
        <el-table-column prop="vehicle_type" label="类型" width="70" />
        <el-table-column prop="valid_from" label="有效期" width="180">
          <template #default="{ row }">
            <span class="mono-sm">{{ formatDate(row.valid_from) }}</span>
            <span class="date-sep">~</span>
            <span class="mono-sm">{{ formatDate(row.valid_to) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="70">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'danger'" size="small" effect="dark">{{ row.status === 1 ? '有效' : '无效' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" show-overflow-tooltip />
        <el-table-column label="操作" fixed="right" width="120">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleEdit(row)">编辑</el-button>
            <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="whitelist.length"
          layout="total, sizes, prev, pager, next, jumper"
          size="small"
        />
      </div>
    </el-card>

    <!-- 添加/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="560px" @close="resetForm">
      <el-form :model="formData" :rules="rules" ref="formRef" label-width="90px" size="default">
        <el-form-item label="车牌号" prop="plate_number">
          <el-input v-model="formData.plate_number" :disabled="isEdit" placeholder="如：京A12345" />
        </el-form-item>
        <el-form-item label="车主姓名" prop="owner_name">
          <el-input v-model="formData.owner_name" placeholder="请输入车主姓名" />
        </el-form-item>
        <el-form-item label="联系电话" prop="owner_phone">
          <el-input v-model="formData.owner_phone" placeholder="请输入联系电话" />
        </el-form-item>
        <el-form-item label="车辆类型" prop="vehicle_type">
          <el-select v-model="formData.vehicle_type" placeholder="请选择">
            <el-option label="轿车" value="轿车" /><el-option label="SUV" value="SUV" /><el-option label="货车" value="货车" /><el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="有效期" prop="valid_range">
          <el-date-picker v-model="formData.valid_range" type="datetimerange" range-separator="至" start-placeholder="开始" end-placeholder="结束" value-format="YYYY-MM-DDTHH:mm:ss" />
        </el-form-item>
        <el-form-item label="状态" prop="status">
          <el-switch v-model="formData.status" :active-value="1" :inactive-value="0" active-text="有效" inactive-text="无效" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="formData.remark" type="textarea" :rows="2" placeholder="备注信息" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitLoading">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getWhitelist, createWhitelistVehicle, updateWhitelistVehicle, deleteWhitelistVehicle, getWhitelistStats } from '@/api/whitelist'

const loading = ref(false)
const whitelist = ref([])
const dialogVisible = ref(false)
const dialogTitle = ref('')
const isEdit = ref(false)
const submitLoading = ref(false)
const formRef = ref()

const stats = ref({ total: 0, active: 0, inactive: 0, valid_now: 0, expired: 0 })
const searchForm = reactive({ plate_number: '', status: null })
const pagination = reactive({ page: 1, pageSize: 20 })

const paginatedWhitelist = computed(() => {
  const start = (pagination.page - 1) * pagination.pageSize
  return whitelist.value.slice(start, start + pagination.pageSize)
})
const formData = reactive({ id: null, plate_number: '', owner_name: '', owner_phone: '', vehicle_type: '轿车', valid_range: [], status: 1, remark: '' })
const rules = {
  plate_number: [
    { required: true, message: '请输入车牌号', trigger: 'blur' },
    { pattern: /^[\u4e00-\u9fa5][A-Z][A-Z0-9]{5}$/, message: '车牌号格式不正确（如：京A12345）', trigger: 'blur' }
  ],
  owner_phone: [
    { pattern: /^1[3-9]\d{9}$/, message: '手机号格式不正确', trigger: 'blur' }
  ],
  valid_range: [{ required: true, message: '请选择有效期', trigger: 'change' }]
}

const loadWhitelist = async () => {
  loading.value = true
  try {
    const params = {}
    if (searchForm.plate_number) params.plate_number = searchForm.plate_number
    if (searchForm.status !== null && searchForm.status !== '') params.status = searchForm.status
    const res = await getWhitelist(params)
    whitelist.value = res.data || []
  } catch (error) { ElMessage.error('加载白名单失败') }
  finally { loading.value = false }
}

const loadStats = async () => {
  try { const res = await getWhitelistStats(); stats.value = res.data || stats.value }
  catch (error) { console.error('加载统计失败:', error) }
}

const resetSearch = () => { searchForm.plate_number = ''; searchForm.status = null; loadWhitelist() }

const handleAdd = () => {
  isEdit.value = false; dialogTitle.value = '添加车辆'
  Object.assign(formData, { id: null, plate_number: '', owner_name: '', owner_phone: '', vehicle_type: '轿车', valid_range: [], status: 1, remark: '' })
  dialogVisible.value = true
}

const handleEdit = (row) => {
  isEdit.value = true; dialogTitle.value = '编辑车辆'
  Object.assign(formData, { id: row.id, plate_number: row.plate_number, owner_name: row.owner_name, owner_phone: row.owner_phone, vehicle_type: row.vehicle_type, valid_range: [row.valid_from, row.valid_to], status: row.status, remark: row.remark })
  dialogVisible.value = true
}

const handleSubmit = async () => {
  try { await formRef.value.validate() } catch { return }
  submitLoading.value = true
  try {
    const submitData = { plate_number: formData.plate_number, owner_name: formData.owner_name, owner_phone: formData.owner_phone, vehicle_type: formData.vehicle_type, valid_from: formData.valid_range[0], valid_to: formData.valid_range[1], status: formData.status, remark: formData.remark }
    if (isEdit.value) { await updateWhitelistVehicle(formData.id, submitData); ElMessage.success('更新成功') }
    else { await createWhitelistVehicle(submitData); ElMessage.success('添加成功') }
    dialogVisible.value = false; loadWhitelist(); loadStats()
  } catch (error) { ElMessage.error(error.message || '操作失败') }
  finally { submitLoading.value = false }
}

const handleDelete = (row) => {
  ElMessageBox.confirm(`确定要删除车辆 ${row.plate_number} 吗？`, '删除确认', { type: 'warning' })
    .then(async () => { await deleteWhitelistVehicle(row.id); ElMessage.success('删除成功'); loadWhitelist(); loadStats() })
    .catch(() => {})
}

const resetForm = () => { if (formRef.value) formRef.value.resetFields() }
const formatDate = (time) => { if (!time) return '-'; return new Date(time).toLocaleDateString() }

onMounted(() => { loadWhitelist(); loadStats() })
</script>

<style scoped>
.stats-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px 20px;
  background: var(--bg-card);
  border: 1px solid var(--border-primary);
  border-radius: var(--radius-md);
  transition: all var(--transition-fast);
}

.stat-card:hover { border-color: var(--border-secondary); box-shadow: var(--shadow-sm); }

.stat-card .stat-icon {
  width: 40px;
  height: 40px;
  border-radius: var(--radius-sm);
  background: var(--bg-elevated);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  flex-shrink: 0;
}

.stat-card.success .stat-icon { color: var(--accent-success); background: rgba(34, 197, 94, 0.1); }
.stat-card.accent .stat-icon { color: var(--accent-primary-light); background: rgba(99, 102, 241, 0.1); }
.stat-card.danger .stat-icon { color: var(--accent-danger); background: rgba(239, 68, 68, 0.1); }

.stat-content { display: flex; flex-direction: column; }
.stat-value { font-size: 24px; font-weight: 700; font-family: 'JetBrains Mono', monospace; color: var(--text-primary); line-height: 1.2; }
.stat-label { font-size: 11px; color: var(--text-tertiary); margin-top: 2px; text-transform: uppercase; letter-spacing: 0.5px; }

.card-header { display: flex; justify-content: space-between; align-items: center; }
.header-title { display: flex; align-items: center; gap: 8px; font-weight: 600; font-size: 14px; color: var(--text-primary); }
.title-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--accent-primary); }
.header-actions { display: flex; align-items: center; gap: 8px; }

.search-bar { display: flex; gap: 8px; margin-bottom: 16px; align-items: center; }

.plate-text { font-family: 'JetBrains Mono', monospace; font-weight: 600; color: var(--text-primary); }
.mono-sm { font-size: 12px; font-family: 'JetBrains Mono', monospace; color: var(--text-secondary); }
.date-sep { margin: 0 4px; color: var(--text-tertiary); font-size: 12px; }
.pagination-wrapper { display: flex; justify-content: flex-end; margin-top: 16px; }
</style>
