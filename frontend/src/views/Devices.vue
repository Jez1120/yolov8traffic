<template>
  <div class="devices-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="header-title"><span class="title-dot"></span>设备管理</span>
          <el-button type="primary" size="small" @click="handleAdd">添加设备</el-button>
        </div>
      </template>
      <div class="search-bar">
        <el-select v-model="searchForm.status" placeholder="设备状态" clearable size="small" style="width:120px" @change="loadDevices">
          <el-option label="在线" value="online" /><el-option label="离线" value="offline" /><el-option label="异常" value="error" />
        </el-select>
      </div>
      <el-table :data="paginatedDevices" v-loading="loading" size="small">
        <el-table-column prop="device_id" label="设备ID" width="120"><template #default="{ row }"><span class="mono">{{ row.device_id }}</span></template></el-table-column>
        <el-table-column prop="device_name" label="设备名称" width="150" />
        <el-table-column prop="device_type" label="类型" width="80"><template #default="{ row }"><el-tag size="small" effect="plain">{{ row.device_type }}</el-tag></template></el-table-column>
        <el-table-column prop="ip_address" label="IP地址" width="130"><template #default="{ row }"><span class="mono">{{ row.ip_address }}</span></template></el-table-column>
        <el-table-column prop="location" label="位置" width="120" />
        <el-table-column prop="status" label="状态" width="80">
          <template #default="{ row }">
            <div class="status-cell">
              <span class="status-dot" :class="row.status"></span>
              <span>{{ getStatusText(row.status) }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="last_heartbeat" label="最后心跳" width="160">
          <template #default="{ row }"><span class="mono-sm">{{ row.last_heartbeat ? formatTime(row.last_heartbeat) : '-' }}</span></template>
        </el-table-column>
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
          :total="devices.length"
          layout="total, sizes, prev, pager, next, jumper"
          size="small"
        />
      </div>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="560px">
      <el-form :model="formData" :rules="rules" ref="formRef" label-width="90px" size="default">
        <el-form-item label="设备ID" prop="device_id"><el-input v-model="formData.device_id" :disabled="isEdit" /></el-form-item>
        <el-form-item label="设备名称" prop="device_name"><el-input v-model="formData.device_name" /></el-form-item>
        <el-form-item label="设备类型" prop="device_type"><el-select v-model="formData.device_type"><el-option label="摄像头" value="camera" /><el-option label="传感器" value="sensor" /></el-select></el-form-item>
        <el-form-item label="IP地址" prop="ip_address"><el-input v-model="formData.ip_address" /></el-form-item>
        <el-form-item label="推流地址" prop="stream_url"><el-input v-model="formData.stream_url" /></el-form-item>
        <el-form-item label="设备位置" prop="location"><el-input v-model="formData.location" /></el-form-item>
        <el-form-item label="描述" prop="description"><el-input v-model="formData.description" type="textarea" :rows="2" /></el-form-item>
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
import { getDevices, createDevice, updateDevice, deleteDevice } from '@/api/devices'

const loading = ref(false)
const devices = ref([])
const dialogVisible = ref(false)
const dialogTitle = ref('')
const isEdit = ref(false)
const submitLoading = ref(false)
const formRef = ref()
const searchForm = reactive({ status: '' })
const pagination = reactive({ page: 1, pageSize: 20 })

const paginatedDevices = computed(() => {
  const start = (pagination.page - 1) * pagination.pageSize
  return devices.value.slice(start, start + pagination.pageSize)
})
const formData = reactive({ device_id: '', device_name: '', device_type: 'camera', ip_address: '', stream_url: '', location: '', description: '' })
const rules = {
  device_id: [{ required: true, message: '请输入设备ID', trigger: 'blur' }],
  device_name: [{ required: true, message: '请输入设备名称', trigger: 'blur' }],
  ip_address: [
    { required: true, message: '请输入IP地址', trigger: 'blur' },
    { pattern: /^(\d{1,3}\.){3}\d{1,3}$/, message: 'IP地址格式不正确', trigger: 'blur' }
  ],
  stream_url: [
    { required: true, message: '请输入推流地址', trigger: 'blur' },
    { pattern: /^(rtsp|rtmp|http):\/\/.+/, message: '推流地址格式不正确（需以rtsp/rtmp/http开头）', trigger: 'blur' }
  ]
}

const loadDevices = async () => {
  loading.value = true
  try { const res = await getDevices(searchForm); devices.value = res.data } catch (e) { ElMessage.error('加载设备列表失败') }
  finally { loading.value = false }
}

const handleAdd = () => { isEdit.value = false; dialogTitle.value = '添加设备'; Object.assign(formData, { device_id: '', device_name: '', device_type: 'camera', ip_address: '', stream_url: '', location: '', description: '' }); dialogVisible.value = true }
const handleEdit = (row) => { isEdit.value = true; dialogTitle.value = '编辑设备'; Object.assign(formData, row); dialogVisible.value = true }

const handleSubmit = async () => {
  await formRef.value.validate()
  submitLoading.value = true
  try {
    if (isEdit.value) { await updateDevice(formData.id, formData); ElMessage.success('更新成功') }
    else { await createDevice(formData); ElMessage.success('创建成功') }
    dialogVisible.value = false; loadDevices()
  } catch (e) { ElMessage.error(e.message || '操作失败') }
  finally { submitLoading.value = false }
}

const handleDelete = (row) => {
  ElMessageBox.confirm('确定要删除该设备吗？', '删除确认', { type: 'warning' })
    .then(async () => { await deleteDevice(row.id); ElMessage.success('删除成功'); loadDevices() }).catch(() => {})
}

const getStatusText = (s) => ({ online: '在线', offline: '离线', error: '异常' }[s] || s)
const formatTime = (t) => new Date(t).toLocaleString()

onMounted(() => { loadDevices() })
</script>

<style scoped>
.card-header { display: flex; justify-content: space-between; align-items: center; }
.header-title { display: flex; align-items: center; gap: 8px; font-weight: 600; font-size: 14px; color: var(--text-primary); }
.title-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--accent-primary); }
.search-bar { display: flex; gap: 8px; margin-bottom: 16px; }
.mono { font-family: 'JetBrains Mono', monospace; font-weight: 500; color: var(--text-primary); }
.mono-sm { font-size: 12px; font-family: 'JetBrains Mono', monospace; color: var(--text-secondary); }

.status-cell { display: flex; align-items: center; gap: 6px; }
.status-dot { width: 6px; height: 6px; border-radius: 50%; }
.status-dot.online { background: var(--accent-success); box-shadow: 0 0 6px rgba(34, 197, 94, 0.5); }
.status-dot.offline { background: var(--text-tertiary); }
.status-dot.error { background: var(--accent-danger); box-shadow: 0 0 6px rgba(239, 68, 68, 0.5); }
.pagination-wrapper { display: flex; justify-content: flex-end; margin-top: 16px; }
</style>
