import request from './request'

// ==================== 设备管理 ====================
export const deviceAPI = {
  getList: (params) => request.get('/devices', { params }),
  getDetail: (deviceId) => request.get(`/devices/${deviceId}`),
  create: (data) => request.post('/devices', data),
  update: (deviceId, data) => request.put(`/devices/${deviceId}`, data),
  delete: (deviceId) => request.delete(`/devices/${deviceId}`),
  heartbeat: (deviceId) => request.post(`/devices/${deviceId}/heartbeat`)
}

// ==================== 告警管理 ====================
export const alertAPI = {
  getList: (params) => request.get('/alerts', { params }),
  getDetail: (alertId) => request.get(`/alerts/${alertId}`),
  confirm: (alertId, data) => request.post(`/alerts/${alertId}/confirm`, data),
  getStatistics: () => request.get('/alerts/statistics/summary'),
  getTodayStats: () => request.get('/alerts/stats/today')
}

// ==================== 白名单管理 ====================
export const whitelistAPI = {
  getList: (params) => request.get('/whitelist', { params }),
  getDetail: (id) => request.get(`/whitelist/${id}`),
  create: (data) => request.post('/whitelist', data),
  update: (id, data) => request.put(`/whitelist/${id}`, data),
  delete: (id) => request.delete(`/whitelist/${id}`),
  check: (plateNumber) => request.get(`/whitelist/check/${plateNumber}`),
  getStats: () => request.get('/whitelist/stats/summary')
}

// ==================== 识别服务 ====================
export const recognitionAPI = {
  getPlate: (params) => request.get('/recognition/plate', { params }),
  getPlateHistory: (params) => request.get('/recognition/plate/history', { params }),
  getVehicle: (params) => request.get('/recognition/vehicle', { params })
}

// ==================== 拥堵检测 ====================
export const congestionAPI = {
  getCurrent: (params) => request.get('/congestion/current', { params }),
  getHeatmap: (params) => request.get('/congestion/heatmap', { params }),
  getTrend: (params) => request.get('/congestion/trend', { params }),
  getStatistics: (params) => request.get('/congestion/statistics', { params })
}

// ==================== 视频流控制 ====================
export const streamAPI = {
  getList: () => request.get('/streams/list'),
  getActive: () => request.get('/streams/active'),
  getStatus: (deviceId) => request.get(`/streams/${deviceId}/status`),
  start: (deviceId) => request.post(`/streams/${deviceId}/start`),
  stop: (deviceId) => request.post(`/streams/${deviceId}/stop`),
  startAll: () => request.post('/streams/start-all'),
  stopAll: () => request.post('/streams/stop-all')
}

// ==================== 数据统计 ====================
export const statisticsAPI = {
  getOverview: () => request.get('/statistics/overview'),
  getPlateTrend: (days) => request.get('/statistics/plate/trend', { params: { days } }),
  getAlertTrend: (days) => request.get('/statistics/alert/trend', { params: { days } }),
  getAlertTypeDistribution: (days) => request.get('/statistics/alert/type-distribution', { params: { days } }),
  getPlateHourly: () => request.get('/statistics/plate/hourly'),
  getWhitelistSummary: () => request.get('/statistics/whitelist/summary'),
  getParkingSummary: (days) => request.get('/statistics/parking/summary', { params: { days } }),
  getAnomalySummary: (days) => request.get('/statistics/anomaly/summary', { params: { days } }),
  getCongestionTrend: (days) => request.get('/statistics/congestion/trend', { params: { days } }),
  getAnomalyDistribution: (days) => request.get('/statistics/anomaly/distribution', { params: { days } })
}

// ==================== 系统管理 ====================
export const systemAPI = {
  getStatus: () => request.get('/system/status'),
  getConfig: () => request.get('/system/config'),
  updateConfig: (data) => request.put('/system/config', data),
  reset: (data) => request.post('/system/reset', data),
  getMonitorHistory: (params) => request.get('/system/monitor/history', { params }),
  getAuditLogs: (params) => request.get('/system/audit/logs', { params })
}

// ==================== 禁停区域管理 ====================
export const parkingZoneAPI = {
  getList: (params) => request.get('/parking-zones', { params }),
  getDetail: (zoneId) => request.get(`/parking-zones/${zoneId}`),
  create: (data) => request.post('/parking-zones', data),
  update: (zoneId, data) => request.put(`/parking-zones/${zoneId}`, data),
  delete: (zoneId) => request.delete(`/parking-zones/${zoneId}`)
}

// ==================== 视频上传 ====================
export const videoUploadAPI = {
  upload: (deviceId, file) => {
    const formData = new FormData()
    formData.append('file', file)
    return request.post(`/video-upload/upload/${deviceId}`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  listFiles: () => request.get('/video-upload/files'),
  deleteFile: (fileName) => request.delete(`/video-upload/files/${fileName}`)
}