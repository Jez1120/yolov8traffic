import request from './request'

export function getOverview() {
  return request({ url: '/statistics/overview', method: 'get' })
}

export function getPlateTrend(days = 7) {
  return request({ url: '/statistics/plate/trend', method: 'get', params: { days } })
}

export function getAlertTrend(days = 7) {
  return request({ url: '/statistics/alert/trend', method: 'get', params: { days } })
}

export function getAlertTypeDistribution(days = 30) {
  return request({ url: '/statistics/alert/type-distribution', method: 'get', params: { days } })
}

export function getPlateHourly() {
  return request({ url: '/statistics/plate/hourly', method: 'get' })
}

export function getWhitelistSummary() {
  return request({ url: '/statistics/whitelist/summary', method: 'get' })
}

export function getParkingSummary(days = 7) {
  return request({ url: '/statistics/parking/summary', method: 'get', params: { days } })
}

export function getAnomalySummary(days = 7) {
  return request({ url: '/statistics/anomaly/summary', method: 'get', params: { days } })
}

export function getCongestionTrend(days = 7) {
  return request({ url: '/statistics/congestion/trend', method: 'get', params: { days } })
}

export function getAnomalyDistribution(days = 30) {
  return request({ url: '/statistics/anomaly/distribution', method: 'get', params: { days } })
}