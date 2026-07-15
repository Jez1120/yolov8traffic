/**
 * 告警管理API
 */
import request from './request'

export function getAlerts(params) {
  return request({
    url: '/alerts/',
    method: 'get',
    params
  })
}

export function getAlert(id) {
  return request({
    url: `/alerts/${id}`,
    method: 'get'
  })
}

export function confirmAlert(id, data) {
  return request({
    url: `/alerts/${id}/confirm`,
    method: 'post',
    data
  })
}

export function getAlertStats() {
  return request({
    url: '/alerts/stats/today',
    method: 'get'
  })
}
