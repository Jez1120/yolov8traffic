<template>
  <div class="flv-player" :style="{ height: height + 'px' }">
    <video ref="videoRef" class="video-element" muted autoplay playsinline />
    <div v-if="!isPlaying" class="video-placeholder">
      <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#4b5563" stroke-width="1.5">
        <rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/>
      </svg>
      <p>{{ statusText }}</p>
    </div>
    <!-- 流信息叠加 -->
    <div v-if="isPlaying" class="stream-info-overlay">
      <span class="info-badge live">LIVE</span>
      <span class="info-badge">{{ deviceId }}</span>
      <span class="info-badge flv-tag">fMP4</span>
      <span class="info-badge delay">{{ latencyMs }}ms</span>
    </div>
  </div>
</template>

<script setup>
import { ref, onUnmounted, nextTick } from 'vue'
import flvjs from 'flv.js'

const props = defineProps({
  url: { type: String, default: '' },
  deviceId: { type: String, default: '' },
  height: { type: Number, default: 400 },
  autoPlay: { type: Boolean, default: true }
})

const emit = defineEmits(['status-change', 'error'])

const videoRef = ref(null)
const isPlaying = ref(false)
const statusText = ref('未启动视频流')
const latencyMs = ref(0)

let flvPlayer = null
let latencyTimer = null

const initPlayer = async (url) => {
  if (!url) return
  destroyPlayer()

  if (!flvjs.isSupported()) {
    statusText.value = '浏览器不支持MSE'
    emit('error', '浏览器不支持MSE')
    return
  }

  await nextTick()
  if (!videoRef.value) return

  try {
    statusText.value = '连接中...'

    flvPlayer = flvjs.createPlayer({
      type: 'mp4',           // fMP4格式
      url: url,
      isLive: true,
      hasAudio: false,        // 暂不需要音频
      hasVideo: true,
      cors: true
    }, {
      enableWorker: true,
      enableStashBuffer: false,   // 关键：禁用缓冲，降低延迟
      stashInitialSize: 32,       // 最小初始缓冲(KB)
      autoCleanupSourceBuffer: true,
      autoCleanupMaxBackwardDuration: 1,
      autoCleanupMinBackwardDuration: 0.5,
      lazyLoadMaxDuration: 1,
      lazyLoadMinDuration: 0.5,
      seekType: 'range',
      liveBufferLatencyChasing: true,       // 关键：追赶直播延迟
      liveBufferLatencyChasingOnPaused: true,
      liveSyncDurationCount: 1,             // 只保留1个GOP
      liveMaxLatencyDuration: 1,            // 最大允许1秒延迟
      liveTargetLatency: 0.2                // 目标延迟0.2秒
    })

    flvPlayer.attachMediaElement(videoRef.value)

    flvPlayer.on(flvjs.Events.ERROR, (errorType, errorDetail, errorInfo) => {
      console.error('fMP4播放错误:', errorType, errorDetail)
      statusText.value = '播放失败'
      isPlaying.value = false
      emit('error', { type: errorType, detail: errorDetail })
    })

    // 数据到达后自动播放
    flvPlayer.on(flvjs.Events.MEDIA_INFO, () => {
      if (props.autoPlay && !isPlaying.value) {
        videoRef.value.play().then(() => {
          isPlaying.value = true
          statusText.value = ''
          emit('status-change', 'playing')
          startLatencyMonitor()
        }).catch(e => {
          if (e.name !== 'AbortError') console.warn('play:', e)
        })
      }
    })

    flvPlayer.load()

  } catch (e) {
    console.error('fMP4初始化失败:', e)
    statusText.value = '初始化失败'
    emit('error', e.message)
  }
}

// 延迟监控：如果缓冲超过1秒，跳到最新位置
const startLatencyMonitor = () => {
  if (latencyTimer) clearInterval(latencyTimer)
  latencyTimer = setInterval(() => {
    if (!videoRef.value || !isPlaying.value) return

    const buffered = videoRef.value.buffered
    if (buffered.length > 0) {
      const end = buffered.end(buffered.length - 1)
      const current = videoRef.value.currentTime
      const delay = (end - current) * 1000
      latencyMs.value = Math.round(delay)

      // 如果延迟超过0.8秒，跳到最新位置
      if (delay > 800) {
        videoRef.value.currentTime = end - 0.1
      }
    }
  }, 200)
}

const destroyPlayer = () => {
  if (latencyTimer) {
    clearInterval(latencyTimer)
    latencyTimer = null
  }
  latencyMs.value = 0

  if (flvPlayer) {
    try {
      flvPlayer.pause()
      flvPlayer.unload()
      flvPlayer.detachMediaElement()
      flvPlayer.destroy()
    } catch (e) {
      console.warn('fMP4销毁异常:', e)
    }
    flvPlayer = null
  }
  isPlaying.value = false
}

const play = () => {
  if (videoRef.value) {
    videoRef.value.play().catch(e => {
      if (e.name !== 'AbortError') console.warn('play:', e)
    })
    isPlaying.value = true
    emit('status-change', 'playing')
  }
}

const pause = () => {
  if (videoRef.value) {
    videoRef.value.pause()
    isPlaying.value = false
  }
}

onUnmounted(() => {
  destroyPlayer()
})

defineExpose({ play, pause, isPlaying, initPlayer, destroyPlayer })
</script>

<style scoped>
.flv-player {
  width: 100%;
  background: #000;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-sm, 6px);
  overflow: hidden;
}

.video-element {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}

.video-placeholder {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--text-tertiary, #6b7280);
  font-size: 13px;
}

.video-placeholder p {
  margin-top: 12px;
}

.stream-info-overlay {
  position: absolute;
  top: 10px;
  left: 10px;
  display: flex;
  gap: 6px;
  z-index: 10;
}

.info-badge {
  background: rgba(0, 0, 0, 0.7);
  color: #22c55e;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  font-family: 'JetBrains Mono', monospace;
  backdrop-filter: blur(4px);
}

.info-badge.live {
  color: #ef4444;
  font-weight: 700;
  animation: blink 1.5s infinite;
}

.info-badge.flv-tag {
  color: #6366f1;
}

.info-badge.delay {
  color: #f59e0b;
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}
</style>
