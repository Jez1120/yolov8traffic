/**
 * 白名单管理API
 */
import request from './request'

/**
 * 获取白名单列表
 * @param {Object} params - 查询参数
 * @param {string} [params.plate_number] - 车牌号搜索
 * @param {number} [params.status] - 状态筛选
 */
export function getWhitelist(params) {
  return request({
    url: '/whitelist/',
    method: 'get',
    params
  })
}

/**
 * 获取白名单车辆详情
 * @param {number} id - 车辆ID
 */
export function getWhitelistVehicle(id) {
  return request({
    url: `/whitelist/${id}`,
    method: 'get'
  })
}

/**
 * 添加白名单车辆
 * @param {Object} data - 车辆数据
 */
export function createWhitelistVehicle(data) {
  return request({
    url: '/whitelist/',
    method: 'post',
    data
  })
}

/**
 * 更新白名单车辆
 * @param {number} id - 车辆ID
 * @param {Object} data - 更新数据
 */
export function updateWhitelistVehicle(id, data) {
  return request({
    url: `/whitelist/${id}`,
    method: 'put',
    data
  })
}

/**
 * 删除白名单车辆
 * @param {number} id - 车辆ID
 */
export function deleteWhitelistVehicle(id) {
  return request({
    url: `/whitelist/${id}`,
    method: 'delete'
  })
}

/**
 * 检查车牌是否在白名单中
 * @param {string} plateNumber - 车牌号
 */
export function checkWhitelist(plateNumber) {
  return request({
    url: `/whitelist/check/${plateNumber}`,
    method: 'get'
  })
}

/**
 * 获取白名单统计信息
 */
export function getWhitelistStats() {
  return request({
    url: '/whitelist/stats/summary',
    method: 'get'
  })
}