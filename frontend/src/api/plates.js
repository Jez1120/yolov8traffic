/**
 * 车牌识别API
 */
import request from './request'

export function getPlateRecords(params) {
  return request({
    url: '/plates/',
    method: 'get',
    params
  })
}

export function getPlateRecord(id) {
  return request({
    url: `/plates/${id}`,
    method: 'get'
  })
}

export function getTodayStats() {
  return request({
    url: '/plates/stats/today',
    method: 'get'
  })
}

export function checkWhitelist(plateNumber) {
  return request({
    url: `/plates/whitelist/check/${plateNumber}`,
    method: 'get'
  })
}
