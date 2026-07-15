<template>
  <div class="video-upload-btn" style="display: inline-block">
    <el-button type="warning" size="small" :loading="uploading" :disabled="disabled" @click="triggerUpload">
      上传视频
    </el-button>
    <input
      ref="fileInputRef"
      type="file"
      accept="video/mp4,video/avi,video/mov,video/mkv,video/flv,video/wmv"
      style="display: none"
      @change="onFileChange"
    />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { videoUploadAPI } from '@/api'

const props = defineProps({
  deviceId: { type: String, required: true },
  disabled: { type: Boolean, default: false }
})

const emit = defineEmits(['uploaded'])

const fileInputRef = ref(null)
const uploading = ref(false)

const triggerUpload = () => {
  fileInputRef.value?.click()
}

const onFileChange = async (e) => {
  const file = e.target.files?.[0]
  if (!file) return

  // 校验大小（最大500MB）
  if (file.size > 500 * 1024 * 1024) {
    ElMessage.error('视频文件不能超过500MB')
    return
  }

  uploading.value = true
  try {
    const res = await videoUploadAPI.upload(props.deviceId, file)
    ElMessage.success(`视频已上传，AI处理已启动`)
    emit('uploaded', res.data)
  } catch (err) {
    ElMessage.error('上传失败: ' + (err.response?.data?.detail || err.message))
  } finally {
    uploading.value = false
    // 清空input，允许重复选择同一文件
    if (fileInputRef.value) fileInputRef.value.value = ''
  }
}
</script>
