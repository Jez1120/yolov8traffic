"""
API路由注册
"""
from fastapi import APIRouter
from .auth import router as auth_router

router = APIRouter()

# 注册各个模块的路由
router.include_router(auth_router, prefix="/auth", tags=["认证"])

# TODO: 注册其他路由（待创建）
# from .devices import router as devices_router
# from .plates import router as plates_router
# from .alerts import router as alerts_router
# from .parking import router as parking_router
# from .anomaly import router as anomaly_router
# from .congestion import router as congestion_router
# from .models import router as models_router
# from .configs import router as configs_router
# from .system import router as system_router

# router.include_router(devices_router, prefix="/devices", tags=["设备管理"])
# router.include_router(plates_router, prefix="/plates", tags=["车牌识别"])
# router.include_router(alerts_router, prefix="/alerts", tags=["告警管理"])
# router.include_router(parking_router, prefix="/parking", tags=["违停检测"])
# router.include_router(anomaly_router, prefix="/anomaly", tags=["异常检测"])
# router.include_router(congestion_router, prefix="/congestion", tags=["拥堵检测"])
# router.include_router(models_router, prefix="/models", tags=["模型管理"])
# router.include_router(configs_router, prefix="/configs", tags=["系统配置"])
# router.include_router(system_router, prefix="/system", tags=["系统监控"])
