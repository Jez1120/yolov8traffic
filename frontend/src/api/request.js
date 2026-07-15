import axios from 'axios'
import { ElMessage } from 'element-plus'

// 创建axios实例
const request = axios.create({
  baseURL: '/api',
  timeout: 10000
})

// 请求拦截器
request.interceptors.request.use(
  config => {
    // 添加token
    const token = localStorage.getItem('token')
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`
    }
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

// 响应拦截器
request.interceptors.response.use(
  response => {
    const res = response.data
    
    // 根据code判断请求是否成功
    if (res.code !== 0) {
      ElMessage.error(res.message || '请求失败')
      return Promise.reject(new Error(res.message || '请求失败'))
    }
    
    return res
  },
  error => {
    // 处理401未授权 - 自动跳转登录页
    if (error.response && error.response.status === 401) {
      // 清除无效的token和用户信息
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      
      // 避免重复提示
      if (!window._isRedirectingToLogin) {
        window._isRedirectingToLogin = true
        ElMessage.warning('登录已过期，请重新登录')
        // 延迟跳转，避免多个请求同时触发
        setTimeout(() => {
          window._isRedirectingToLogin = false
          // 仅在非登录页时跳转
          if (window.location.pathname !== '/login') {
            window.location.href = '/login'
          }
        }, 500)
      }
    } else if (error.response && error.response.status === 403) {
      ElMessage.error('没有操作权限')
    } else {
      ElMessage.error(error.response?.data?.detail || error.message || '网络错误')
    }
    return Promise.reject(error)
  }
)

export default request
