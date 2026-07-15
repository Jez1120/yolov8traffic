<template>
  <div class="statistics-page">
    <div class="filter-bar">
      <div class="filter-group">
        <span class="filter-label">统计时间范围</span>
        <el-radio-group v-model="dateRange" @change="loadAllData" size="small">
          <el-radio-button :value="7">近7天</el-radio-button>
          <el-radio-button :value="14">近14天</el-radio-button>
          <el-radio-button :value="30">近30天</el-radio-button>
        </el-radio-group>
      </div>
      <el-button type="primary" size="small" @click="loadAllData" :loading="loading">刷新数据</el-button>
    </div>

    <div class="overview-row">
      <div class="overview-card">
        <div class="ov-icon blue"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/><path d="M9 21V9"/></svg></div>
        <div class="ov-content"><span class="ov-value">{{ overview.today_plates }}</span><span class="ov-label">今日车牌识别</span></div>
      </div>
      <div class="overview-card">
        <div class="ov-icon green"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg></div>
        <div class="ov-content"><span class="ov-value">{{ overview.today_whitelist }}</span><span class="ov-label">白名单车辆</span></div>
      </div>
      <div class="overview-card">
        <div class="ov-icon amber"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg></div>
        <div class="ov-content"><span class="ov-value">{{ overview.today_alerts }}</span><span class="ov-label">今日告警</span></div>
      </div>
      <div class="overview-card">
        <div class="ov-icon red"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg></div>
        <div class="ov-content"><span class="ov-value">{{ overview.today_pending }}</span><span class="ov-label">待处理告警</span></div>
      </div>
      <div class="overview-card">
        <div class="ov-icon purple"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg></div>
        <div class="ov-content"><span class="ov-value">{{ overview.today_parking }}</span><span class="ov-label">今日违停</span></div>
      </div>
      <div class="overview-card">
        <div class="ov-icon orange"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg></div>
        <div class="ov-content"><span class="ov-value">{{ overview.today_anomaly }}</span><span class="ov-label">今日道路异常</span></div>
      </div>
    </div>

    <el-row :gutter="16" style="margin-bottom:16px">
      <el-col :span="12"><el-card><template #header><span class="chart-title">车牌识别趋势</span></template><div ref="plateTrendRef" class="chart-container"></div></el-card></el-col>
      <el-col :span="12"><el-card><template #header><span class="chart-title">拥堵度变化趋势</span></template><div ref="congestionTrendRef" class="chart-container"></div></el-card></el-col>
    </el-row>
    <el-row :gutter="16" style="margin-bottom:16px">
      <el-col :span="12"><el-card><template #header><span class="chart-title">违停事件趋势</span></template><div ref="parkingTrendRef" class="chart-container"></div></el-card></el-col>
      <el-col :span="12"><el-card><template #header><span class="chart-title">道路异常事件趋势</span></template><div ref="anomalyTrendRef" class="chart-container"></div></el-card></el-col>
    </el-row>
    <el-row :gutter="16" style="margin-bottom:16px">
      <el-col :span="12"><el-card><template #header><span class="chart-title">今日识别时段分布</span></template><div ref="plateHourlyRef" class="chart-container"></div></el-card></el-col>
      <el-col :span="12"><el-card><template #header><span class="chart-title">告警类型分布</span></template><div ref="alertTypeRef" class="chart-container"></div></el-card></el-col>
    </el-row>
    <el-row :gutter="16" style="margin-bottom:16px">
      <el-col :span="12"><el-card><template #header><span class="chart-title">异常类型分布</span></template><div ref="anomalyTypeRef" class="chart-container"></div></el-card></el-col>
      <el-col :span="12"><el-card><template #header><span class="chart-title">异常位置分布</span></template><div ref="anomalyPosRef" class="chart-container"></div></el-card></el-col>
    </el-row>
    <el-row :gutter="16">
      <el-col :span="8"><el-card><template #header><span class="chart-title">白名单状态</span></template><div ref="whitelistRef" class="chart-container"></div></el-card></el-col>
      <el-col :span="8"><el-card><template #header><span class="chart-title">异常车道分布</span></template><div ref="anomalyLaneRef" class="chart-container"></div></el-card></el-col>
      <el-col :span="8"><el-card><template #header><span class="chart-title">告警趋势</span></template><div ref="alertTrendRef" class="chart-container"></div></el-card></el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getOverview, getPlateTrend, getAlertTrend, getAlertTypeDistribution, getPlateHourly, getWhitelistSummary, getParkingSummary, getAnomalySummary, getCongestionTrend, getAnomalyDistribution } from '@/api/statistics'

const loading = ref(false)
const dateRange = ref(7)
const overview = ref({ today_plates: 0, today_whitelist: 0, today_alerts: 0, today_pending: 0, whitelist_total: 0, today_parking: 0, today_anomaly: 0 })

const plateTrendRef = ref(null)
const congestionTrendRef = ref(null)
const parkingTrendRef = ref(null)
const anomalyTrendRef = ref(null)
const plateHourlyRef = ref(null)
const alertTypeRef = ref(null)
const anomalyTypeRef = ref(null)
const anomalyPosRef = ref(null)
const whitelistRef = ref(null)
const anomalyLaneRef = ref(null)
const alertTrendRef = ref(null)

let charts = []

const darkTheme = {
  textStyle: { color: '#94a3b8' },
  legend: { textStyle: { color: '#94a3b8', fontSize: 11 } },
  grid: { left: '3%', right: '4%', bottom: '12%', top: '10%', containLabel: true },
  xAxis: { axisLine: { lineStyle: { color: 'rgba(255,255,255,0.06)' } }, axisLabel: { color: '#64748b', fontSize: 11 }, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } } },
  yAxis: { axisLine: { show: false }, axisLabel: { color: '#64748b', fontSize: 11 }, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } } }
}

const tooltipStyle = { trigger: 'axis', backgroundColor: '#1a1f2e', borderColor: 'rgba(255,255,255,0.1)', textStyle: { color: '#f1f5f9' } }
const pieTooltip = { trigger: 'item', backgroundColor: '#1a1f2e', borderColor: 'rgba(255,255,255,0.1)', textStyle: { color: '#f1f5f9' } }

const initCharts = () => {
  charts.forEach(c => c?.dispose())
  charts = []
  const refs = [plateTrendRef, congestionTrendRef, parkingTrendRef, anomalyTrendRef, plateHourlyRef, alertTypeRef, anomalyTypeRef, anomalyPosRef, whitelistRef, anomalyLaneRef, alertTrendRef]
  refs.forEach(r => { if (r.value) charts.push(echarts.init(r.value)) })
}

const loadOverview = async () => { try { const res = await getOverview(); overview.value = res.data || overview.value } catch (e) { console.error(e) } }

const loadPlateTrend = async () => {
  try {
    const res = await getPlateTrend(dateRange.value)
    const data = res.data || []
    charts[0]?.setOption({
      ...darkTheme, tooltip: tooltipStyle,
      legend: { data: ['白名单', '非白名单', '总计'], bottom: 0, textStyle: { color: '#94a3b8' } },
      xAxis: { ...darkTheme.xAxis, type: 'category', data: data.map(d => d.date.slice(5)) },
      yAxis: { ...darkTheme.yAxis, type: 'value', minInterval: 1 },
      series: [
        { name: '白名单', type: 'bar', stack: 'd', data: data.map(d => d.whitelist_count), itemStyle: { color: '#22c55e' } },
        { name: '非白名单', type: 'bar', stack: 'd', data: data.map(d => d.non_whitelist_count), itemStyle: { color: '#f59e0b', borderRadius: [2, 2, 0, 0] } },
        { name: '总计', type: 'line', data: data.map(d => d.total), itemStyle: { color: '#6366f1' }, lineStyle: { width: 2 }, smooth: true }
      ]
    })
  } catch (e) { console.error(e) }
}

const loadCongestionTrend = async () => {
  try {
    const res = await getCongestionTrend(dateRange.value)
    const data = res.data || []
    charts[1]?.setOption({
      ...darkTheme, tooltip: tooltipStyle,
      legend: { data: ['平均车辆数', '峰值车辆数', '拥堵等级'], bottom: 0, textStyle: { color: '#94a3b8' } },
      xAxis: { ...darkTheme.xAxis, type: 'category', data: data.map(d => d.date.slice(5)) },
      yAxis: [
        { ...darkTheme.yAxis, type: 'value', name: '车辆数', minInterval: 1 },
        { type: 'value', name: '等级', min: 0, max: 4, axisLabel: { color: '#64748b' }, splitLine: { show: false } }
      ],
      series: [
        { name: '平均车辆数', type: 'bar', data: data.map(d => d.avg_vehicles), itemStyle: { color: '#3b82f6', borderRadius: [3, 3, 0, 0] }, barWidth: '30%' },
        { name: '峰值车辆数', type: 'line', data: data.map(d => d.max_vehicles), itemStyle: { color: '#ef4444' }, lineStyle: { width: 2, type: 'dashed' } },
        { name: '拥堵等级', type: 'line', yAxisIndex: 1, data: data.map(d => d.avg_level), itemStyle: { color: '#f59e0b' }, lineStyle: { width: 2 }, smooth: true, areaStyle: { color: 'rgba(245,158,11,0.1)' } }
      ]
    })
  } catch (e) { console.error(e) }
}

const loadParkingTrend = async () => {
  try {
    const res = await getParkingSummary(dateRange.value)
    const data = (res.data || {}).daily || []
    charts[2]?.setOption({
      ...darkTheme, tooltip: tooltipStyle,
      xAxis: { ...darkTheme.xAxis, type: 'category', data: data.map(d => d.date.slice(5)) },
      yAxis: { ...darkTheme.yAxis, type: 'value', minInterval: 1 },
      series: [{ type: 'bar', data: data.map(d => d.count), itemStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: '#f59e0b' }, { offset: 1, color: '#d97706' }]), borderRadius: [3, 3, 0, 0] }, barWidth: '45%' }]
    })
  } catch (e) { console.error(e) }
}

const loadAnomalyTrend = async () => {
  try {
    const res = await getAnomalySummary(dateRange.value)
    const data = (res.data || {}).daily || []
    charts[3]?.setOption({
      ...darkTheme, tooltip: tooltipStyle,
      xAxis: { ...darkTheme.xAxis, type: 'category', data: data.map(d => d.date.slice(5)) },
      yAxis: { ...darkTheme.yAxis, type: 'value', minInterval: 1 },
      series: [{ type: 'bar', data: data.map(d => d.count), itemStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: '#ef4444' }, { offset: 1, color: '#b91c1c' }]), borderRadius: [3, 3, 0, 0] }, barWidth: '45%' }]
    })
  } catch (e) { console.error(e) }
}

const loadPlateHourly = async () => {
  try {
    const res = await getPlateHourly()
    const data = res.data || []
    charts[4]?.setOption({
      ...darkTheme, tooltip: tooltipStyle,
      xAxis: { ...darkTheme.xAxis, type: 'category', data: data.map(d => `${String(d.hour).padStart(2, '0')}:00`), axisLabel: { ...darkTheme.xAxis.axisLabel, interval: 2 } },
      yAxis: { ...darkTheme.yAxis, type: 'value', minInterval: 1 },
      series: [{ type: 'bar', data: data.map(d => d.count), itemStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: '#6366f1' }, { offset: 1, color: '#3b82f6' }]), borderRadius: [3, 3, 0, 0] }, barWidth: '50%' }]
    })
  } catch (e) { console.error(e) }
}

const loadAlertTypeDistribution = async () => {
  try {
    const res = await getAlertTypeDistribution(dateRange.value)
    const data = res.data || {}
    const labels = { parking: '违停告警', anomaly: '异常告警', pedestrian: '行人闯入', non_vehicle: '非机动车', background_anomaly: '路面异常' }
    const pieData = Object.entries(data).map(([k, v]) => ({ name: labels[k] || k, value: v }))
    if (pieData.length === 0) pieData.push({ name: '暂无数据', value: 1 })
    charts[5]?.setOption({
      tooltip: pieTooltip, legend: { bottom: 0, textStyle: { color: '#94a3b8' } },
      series: [{ type: 'pie', radius: ['40%', '70%'], center: ['50%', '45%'], itemStyle: { borderRadius: 6, borderColor: '#1a1f2e', borderWidth: 2 }, label: { color: '#94a3b8', fontSize: 11 }, data: pieData, color: ['#f59e0b', '#ef4444', '#6366f1', '#22c55e', '#6b7280'] }]
    })
  } catch (e) { console.error(e) }
}

const loadAnomalyTypeAndPos = async () => {
  try {
    const [summaryRes, distRes] = await Promise.all([getAnomalySummary(dateRange.value), getAnomalyDistribution(dateRange.value)])
    const typeDist = (summaryRes.data || {}).type_distribution || {}
    const labels = { pedestrian: '行人闯入', non_vehicle: '非机动车', obstacle: '路面障碍物', animal: '动物闯入', debris: '散落物', stalled_vehicle: '故障车辆', background_anomaly: '路面异常' }
    const typePie = Object.entries(typeDist).map(([k, v]) => ({ name: labels[k] || k, value: v }))
    if (typePie.length === 0) typePie.push({ name: '暂无数据', value: 1 })
    charts[6]?.setOption({
      tooltip: pieTooltip, legend: { bottom: 0, textStyle: { color: '#94a3b8' } },
      series: [{ type: 'pie', radius: ['40%', '70%'], center: ['50%', '45%'], itemStyle: { borderRadius: 6, borderColor: '#1a1f2e', borderWidth: 2 }, label: { color: '#94a3b8', fontSize: 11 }, data: typePie, color: ['#ef4444', '#f59e0b', '#6366f1', '#22c55e', '#8b5cf6', '#6b7280'] }]
    })

    const distData = distRes.data || {}
    const points = distData.points || []
    const typeColorMap = { pedestrian: '#ef4444', non_vehicle: '#f59e0b', obstacle: '#6366f1', animal: '#22c55e', debris: '#8b5cf6', stalled_vehicle: '#ec4899', background_anomaly: '#6b7280' }
    const scatterData = {}
    points.forEach(p => {
      const t = labels[p.type] || p.type
      if (!scatterData[t]) scatterData[t] = []
      scatterData[t].push([p.x, p.y])
    })
    const series = Object.entries(scatterData).map(([name, data]) => ({
      name, type: 'scatter', data, symbolSize: 14,
      itemStyle: { color: typeColorMap[Object.keys(labels).find(k => labels[k] === name)] || '#6366f1', borderColor: '#fff', borderWidth: 1 }
    }))
    if (series.length === 0) series.push({ name: '暂无数据', type: 'scatter', data: [], symbolSize: 0 })
    charts[7]?.setOption({
      ...darkTheme, tooltip: { ...pieTooltip, trigger: 'item' },
      legend: { bottom: 0, textStyle: { color: '#94a3b8' } },
      xAxis: { ...darkTheme.xAxis, type: 'value', name: 'X位置', min: 0 },
      yAxis: { ...darkTheme.yAxis, type: 'value', name: 'Y位置', min: 0 },
      series
    })

    const laneCount = distData.lane_count || {}
    const lanePie = Object.entries(laneCount).map(([k, v]) => ({ name: `第${k}车道`, value: v }))
    if (lanePie.length === 0) lanePie.push({ name: '暂无数据', value: 1 })
    charts[9]?.setOption({
      tooltip: pieTooltip, legend: { bottom: 0, textStyle: { color: '#94a3b8' } },
      series: [{ type: 'pie', radius: ['40%', '70%'], center: ['50%', '45%'], itemStyle: { borderRadius: 6, borderColor: '#1a1f2e', borderWidth: 2 }, label: { color: '#94a3b8', fontSize: 11 }, data: lanePie, color: ['#3b82f6', '#f59e0b', '#ef4444', '#22c55e', '#6b7280'] }]
    })
  } catch (e) { console.error(e) }
}

const loadWhitelistSummary = async () => {
  try {
    const res = await getWhitelistSummary()
    const data = res.data || {}
    charts[8]?.setOption({
      tooltip: pieTooltip, legend: { bottom: 0, textStyle: { color: '#94a3b8' } },
      series: [{ type: 'pie', radius: ['40%', '70%'], center: ['50%', '45%'], itemStyle: { borderRadius: 6, borderColor: '#1a1f2e', borderWidth: 2 }, label: { color: '#94a3b8', fontSize: 11 }, data: [
        { name: '当前有效', value: data.valid_now || 0, itemStyle: { color: '#22c55e' } },
        { name: '已过期', value: data.expired || 0, itemStyle: { color: '#ef4444' } },
        { name: '已禁用', value: data.inactive || 0, itemStyle: { color: '#6b7280' } }
      ] }]
    })
  } catch (e) { console.error(e) }
}

const loadAlertTrend = async () => {
  try {
    const res = await getAlertTrend(dateRange.value)
    const data = res.data || []
    charts[10]?.setOption({
      ...darkTheme, tooltip: tooltipStyle,
      legend: { data: ['待处理', '已确认', '已忽略'], bottom: 0, textStyle: { color: '#94a3b8' } },
      xAxis: { ...darkTheme.xAxis, type: 'category', data: data.map(d => d.date.slice(5)) },
      yAxis: { ...darkTheme.yAxis, type: 'value', minInterval: 1 },
      series: [
        { name: '待处理', type: 'bar', stack: 's', data: data.map(d => d.pending), itemStyle: { color: '#f59e0b' } },
        { name: '已确认', type: 'bar', stack: 's', data: data.map(d => d.confirmed), itemStyle: { color: '#22c55e' } },
        { name: '已忽略', type: 'bar', stack: 's', data: data.map(d => d.ignored), itemStyle: { color: '#6b7280', borderRadius: [2, 2, 0, 0] } }
      ]
    })
  } catch (e) { console.error(e) }
}

const loadAllData = async () => {
  loading.value = true
  try {
    await loadOverview()
    await nextTick()
    await Promise.all([loadPlateTrend(), loadCongestionTrend(), loadParkingTrend(), loadAnomalyTrend(), loadPlateHourly(), loadAlertTypeDistribution(), loadAnomalyTypeAndPos(), loadWhitelistSummary(), loadAlertTrend()])
  } catch (e) { console.error(e) }
  finally { loading.value = false }
}

const handleResize = () => { charts.forEach(c => c?.resize()) }

onMounted(async () => {
  await nextTick()
  initCharts()
  window.addEventListener('resize', handleResize)
  loadAllData()
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  charts.forEach(c => c?.dispose())
})
</script>

<style scoped>
.statistics-page { height: 100%; }

.filter-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding: 14px 20px;
  background: var(--bg-card);
  border: 1px solid var(--border-primary);
  border-radius: var(--radius-md);
}

.filter-group { display: flex; align-items: center; gap: 12px; }
.filter-label { font-size: 13px; color: var(--text-secondary); font-weight: 500; }

.overview-row {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 12px;
  margin-bottom: 20px;
}

.overview-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: var(--bg-card);
  border: 1px solid var(--border-primary);
  border-radius: var(--radius-md);
  transition: all var(--transition-fast);
}

.overview-card:hover { border-color: var(--border-secondary); }

.ov-icon {
  width: 36px;
  height: 36px;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.ov-icon.blue { color: #3b82f6; background: rgba(59, 130, 246, 0.1); }
.ov-icon.green { color: #22c55e; background: rgba(34, 197, 94, 0.1); }
.ov-icon.amber { color: #f59e0b; background: rgba(245, 158, 11, 0.1); }
.ov-icon.red { color: #ef4444; background: rgba(239, 68, 68, 0.1); }
.ov-icon.purple { color: #8b5cf6; background: rgba(139, 92, 246, 0.1); }
.ov-icon.orange { color: #f97316; background: rgba(249, 115, 22, 0.1); }

.ov-content { display: flex; flex-direction: column; }
.ov-value { font-size: 22px; font-weight: 700; font-family: 'JetBrains Mono', monospace; color: var(--text-primary); line-height: 1.2; }
.ov-label { font-size: 11px; color: var(--text-tertiary); margin-top: 2px; }

.chart-title { font-weight: 600; font-size: 13px; color: var(--text-primary); }
.chart-container { width: 100%; height: 300px; }
</style>
