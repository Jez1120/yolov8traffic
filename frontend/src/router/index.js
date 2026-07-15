import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    redirect: '/login'
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { title: '登录' }
  },
  {
    path: '/dashboard',
    name: 'Layout',
    component: () => import('@/views/Layout.vue'),
    redirect: '/monitor/gate',
    children: [
      {
        path: '/monitor/gate',
        name: 'GateMonitor',
        component: () => import('@/views/monitor/GateMonitor.vue'),
        meta: { title: '闸机监控' }
      },
      {
        path: '/monitor/congestion',
        name: 'CongestionMonitor',
        component: () => import('@/views/monitor/CongestionMonitor.vue'),
        meta: { title: '拥堵热力图' }
      },
      {
        path: '/monitor/parking',
        name: 'ParkingMonitor',
        component: () => import('@/views/monitor/ParkingMonitor.vue'),
        meta: { title: '禁停区域监控' }
      },
      {
        path: '/monitor/road',
        name: 'RoadMonitor',
        component: () => import('@/views/monitor/RoadMonitor.vue'),
        meta: { title: '道路监控' }
      },
      {
        path: '/statistics',
        name: 'Statistics',
        component: () => import('@/views/Statistics.vue'),
        meta: { title: '数据统计' }
      },
      {
        path: '/alerts',
        name: 'Alerts',
        component: () => import('@/views/Alerts.vue'),
        meta: { title: '告警管理' }
      },
      {
        path: '/devices',
        name: 'Devices',
        component: () => import('@/views/Devices.vue'),
        meta: { title: '设备管理' }
      },
      {
        path: '/whitelist',
        name: 'Whitelist',
        component: () => import('@/views/Whitelist.vue'),
        meta: { title: '白名单管理' }
      },
      {
        path: '/system',
        name: 'System',
        component: () => import('@/views/System.vue'),
        meta: { title: '系统管理' }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

/**
 * 简易JWT token解析，检查是否过期
 * @param {string} token - JWT token
 * @returns {boolean} token是否有效
 */
function isTokenValid(token) {
  if (!token) return false
  try {
    // JWT格式: header.payload.signature
    const parts = token.split('.')
    if (parts.length !== 3) {
      // 兼容旧版非JWT token格式（简单拼接的token），视为无效
      return false
    }
    const payload = JSON.parse(atob(parts[1]))
    if (payload.exp) {
      // exp是秒级时间戳
      return payload.exp * 1000 > Date.now()
    }
    // 没有exp字段的token视为有效（兼容）
    return true
  } catch (e) {
    // 解析失败，视为无效
    return false
  }
}

// 路由守卫
router.beforeEach((to, from, next) => {
  // 设置页面标题
  if (to.meta.title) {
    document.title = to.meta.title + ' - 智慧交通视觉感知系统'
  }

  // 检查是否需要登录
  const token = localStorage.getItem('token')
  
  if (to.path === '/login') {
    // 已登录用户访问登录页，直接跳转首页
    if (token && isTokenValid(token)) {
      next('/monitor/gate')
    } else {
      next()
    }
  } else {
    // 其他页面需要登录
    if (token && isTokenValid(token)) {
      next()
    } else {
      // token无效或过期，清除并跳转登录
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      next('/login')
    }
  }
})

export default router
