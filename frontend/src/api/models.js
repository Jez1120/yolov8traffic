/**
 * AI模型管理API
 */
import request from './request'

/**
 * 获取所有模型列表（含激活状态）
 */
export function getModels() {
  return request({
    url: '/models/list',
    method: 'get'
  })
}

/**
 * 获取所有模型状态摘要
 */
export function getModelsStatus() {
  return request({
    url: '/models/status',
    method: 'get'
  })
}

/**
 * 获取单个模型详情
 * @param {string} modelType - 模型类型 (plate/vehicle/anomaly)
 */
export function getModelDetail(modelType) {
  return request({
    url: `/models/${modelType}`,
    method: 'get'
  })
}

/**
 * 激活模型 - 加载到显存
 * @param {string} modelType - 模型类型 (plate/vehicle/anomaly)
 */
export function activateModel(modelType) {
  return request({
    url: `/models/${modelType}/activate`,
    method: 'post'
  })
}

/**
 * 停用模型 - 卸载释放显存
 * @param {string} modelType - 模型类型 (plate/vehicle/anomaly)
 */
export function deactivateModel(modelType) {
  return request({
    url: `/models/${modelType}/deactivate`,
    method: 'post'
  })
}

/**
 * 刷新模型列表（重新扫描模型目录）
 */
export function refreshModels() {
  return request({
    url: '/models/refresh',
    method: 'post'
  })
}
