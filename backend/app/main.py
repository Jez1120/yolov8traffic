"""
FastAPI主应用
"""
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
import sys

from app.core.config import settings
from app.core.database import engine, Base

# 配置日志
logger.remove()
logger.add(
    sys.stdout,
    level=settings.LOG_LEVEL,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
)
logger.add(
    settings.LOG_FILE,
    rotation=settings.LOG_ROTATION,
    retention=settings.LOG_RETENTION,
    level=settings.LOG_LEVEL,
    encoding="utf-8"
)


# 应用生命周期管理
# 后台任务控制标志
_device_status_task = None


async def _device_status_checker():
    """后台定时任务：检查流状态同步到数据库 + 心跳超时检测"""
    from app.services.video_service import stream_manager
    from app.core import db_persistence
    from app.core.database import SessionLocal
    from app.models import EdgeDevice
    from datetime import datetime, timedelta

    logger.info("设备状态检查任务已启动")
    while True:
        try:
            # 1. 同步内存中的流状态到数据库
            active_ids = stream_manager.get_all_active_streams()
            for device_id in active_ids:
                stream_status = stream_manager.get_stream_status(device_id)
                if stream_status:
                    mem_status = stream_status.get("status")
                    if mem_status == "connected":
                        db_persistence.update_device_heartbeat(device_id)
                    elif mem_status == "error":
                        db_persistence.sync_device_status(device_id, "error")

            # 2. 心跳超时检测：超过3倍心跳间隔未更新的设备设为offline
            db = SessionLocal()
            try:
                timeout_threshold = datetime.now() - timedelta(seconds=settings.WS_HEARTBEAT_INTERVAL * 3)
                stale_devices = db.query(EdgeDevice).filter(
                    EdgeDevice.status == "online",
                    EdgeDevice.last_heartbeat != None,
                    EdgeDevice.last_heartbeat < timeout_threshold
                ).all()
                for device in stale_devices:
                    # 确认流确实不在内存中（可能已停止但数据库未同步）
                    if device.device_id not in active_ids:
                        device.status = "offline"
                        logger.warning(f"设备心跳超时，设为离线: {device.device_id}")
                if stale_devices:
                    db.commit()
            except Exception as e:
                db.rollback()
                logger.error(f"心跳超时检测失败: {e}")
            finally:
                db.close()

        except Exception as e:
            logger.error(f"设备状态检查任务异常: {e}")

        await asyncio.sleep(settings.WS_HEARTBEAT_INTERVAL)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期: 启动和关闭"""
    # === 启动 ===
    logger.info(f"启动 {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"API文档地址: http://{settings.HOST}:{settings.PORT}/docs")
    logger.info(f"数据库: {settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}")
    logger.info(f"ZLMediaKit: {settings.ZLMEDIA_HTTP_URL}")
    
    # 创建数据库表
    Base.metadata.create_all(bind=engine)
    logger.info("数据库表创建完成")
    
    # 初始化AI模型管理器（扫描可用模型，不自动加载）
    from app.services.model_service import model_manager
    model_manager.initialize()
    logger.info("AI模型管理器初始化完成")
    
    import threading
    def _preload():
        try:
            for mt in ["vehicle", "plate", "anomaly"]:
                if mt in model_manager.model_info and model_manager.model_info[mt].get("file_exists"):
                    model_manager.activate_model(mt)
                    logger.info(f"预加载模型: {mt}")
        except Exception as e:
            logger.warning(f"预加载模型失败: {e}")
    threading.Thread(target=_preload, daemon=True).start()
    
    # 启动设备状态检查后台任务
    global _device_status_task
    _device_status_task = asyncio.create_task(_device_status_checker())
    
    yield
    
    # === 关闭 ===
    # 取消后台任务
    if _device_status_task:
        _device_status_task.cancel()
    
    from app.services.video_service import stream_manager
    stream_manager.stop_all()
    
    # 停用所有已激活的模型，释放显存
    from app.services.model_service import model_manager
    for model_type in list(model_manager.active_models.keys()):
        if model_manager.active_models[model_type]:
            model_manager.deactivate_model(model_type)
    
    logger.info("应用关闭")


# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="云边端协同智慧交通视觉感知系统API",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOW_ORIGINS,
    allow_credentials=True,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

# 导入并注册路由
from app.api.auth import router as auth_router
from app.api.devices import router as devices_router
from app.api.plates import router as plates_router
from app.api.alerts import router as alerts_router
from app.api.configs import router as configs_router
from app.api.streams import router as streams_router
from app.api.websocket import router as websocket_router
from app.api.whitelist import router as whitelist_router
from app.api.statistics import router as statistics_router
from app.api.models import router as models_router
from app.api.parking_zones import router as parking_zones_router
from app.api.video_upload import router as video_upload_router

app.include_router(auth_router, prefix=f"{settings.API_PREFIX}/auth", tags=["认证"])
app.include_router(devices_router, prefix=f"{settings.API_PREFIX}/devices", tags=["设备管理"])
app.include_router(plates_router, prefix=f"{settings.API_PREFIX}/plates", tags=["车牌识别"])
app.include_router(alerts_router, prefix=f"{settings.API_PREFIX}/alerts", tags=["告警管理"])
app.include_router(configs_router, prefix=f"{settings.API_PREFIX}/configs", tags=["系统配置"])
app.include_router(streams_router, prefix=f"{settings.API_PREFIX}/streams", tags=["视频流控制"])
app.include_router(websocket_router, tags=["WebSocket"])
app.include_router(whitelist_router, prefix=f"{settings.API_PREFIX}/whitelist", tags=["白名单管理"])
app.include_router(statistics_router, prefix=f"{settings.API_PREFIX}/statistics", tags=["数据统计"])
app.include_router(models_router, prefix=f"{settings.API_PREFIX}/models", tags=["模型管理"])
app.include_router(parking_zones_router, prefix=f"{settings.API_PREFIX}/parking-zones", tags=["禁停区域管理"])
app.include_router(video_upload_router, prefix=f"{settings.API_PREFIX}/video-upload", tags=["视频上传"])


# 根路径
@app.get("/")
async def root():
    """根路径"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": f"/docs"
    }


# 健康检查
@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "healthy"}


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    logger.error(f"未处理的异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"code": -1, "message": "服务器内部错误", "data": None}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
