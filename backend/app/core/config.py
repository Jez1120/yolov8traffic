"""
应用配置模块
"""
from typing import List
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用配置类"""
    
    # 应用配置
    APP_NAME: str = "智慧交通视觉感知系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    API_PREFIX: str = "/api"
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # 数据库配置
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "wisdom_transport"
    DB_CHARSET: str = "utf8mb4"
    
    # JWT配置
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    # ZLMediaKit流媒体配置
    ZLMEDIA_HOST: str = "localhost"
    ZLMEDIA_HTTP_PORT: int = 80
    ZLMEDIA_RTSP_PORT: int = 554
    ZLMEDIA_RTMP_PORT: int = 1935
    ZLMEDIA_WEBRTC_PORT: int = 10000
    
    # AI模型配置
    MODEL_DEVICE: str = "cuda"
    MODEL_CONFIDENCE_THRESHOLD: float = 0.3
    MODEL_IOU_THRESHOLD: float = 0.45
    PLATE_MODEL_PATH: str = "models/plate_detection.pt"
    VEHICLE_MODEL_PATH: str = "models/vehicle_detection.pt"
    ANOMALY_MODEL_PATH: str = "models/anomaly_detection.pt"
    
    # 告警配置
    PARKING_THRESHOLD_SECONDS: int = 30
    MUTE_WINDOW_SECONDS: int = 30
    MUTE_DISTANCE_PIXELS: int = 50
    ENABLE_SOUND_ALERT: bool = True
    ENABLE_POPUP_ALERT: bool = True
    
    # 拥堵检测配置
    CONGESTION_GRID_ROWS: int = 4
    CONGESTION_GRID_COLS: int = 4
    CONGESTION_LEVEL_THRESHOLDS: List[float] = [0, 0.25, 0.5, 0.75, 1.0]
    CONGESTION_MAX_VEHICLES_PER_ZONE: int = 10  # 每个网格区域最大车辆数（用于密度计算）
    
    # 流配置
    TARGET_FPS: int = 10
    STREAM_RESOLUTION: str = "1080p"
    STREAM_CODEC: str = "H.264"
    
    # WebSocket配置
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_MESSAGE_QUEUE_SIZE: int = 100
    
    # CORS配置
    CORS_ALLOW_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    CORS_ALLOW_METHODS: List[str] = ["*"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/app.log"
    LOG_ROTATION: str = "100 MB"
    LOG_RETENTION: str = "30 days"
    
    @property
    def DATABASE_URL(self) -> str:
        """数据库连接URL"""
        return f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset={self.DB_CHARSET}"
    
    @property
    def ZLMEDIA_HTTP_URL(self) -> str:
        """ZLMediaKit HTTP地址"""
        return f"http://{self.ZLMEDIA_HOST}:{self.ZLMEDIA_HTTP_PORT}"
    
    @property
    def ZLMEDIA_RTSP_URL(self) -> str:
        """ZLMediaKit RTSP地址"""
        return f"rtsp://{self.ZLMEDIA_HOST}:{self.ZLMEDIA_RTSP_PORT}"
    
    @property
    def ZLMEDIA_RTMP_URL(self) -> str:
        """ZLMediaKit RTMP地址"""
        return f"rtmp://{self.ZLMEDIA_HOST}:{self.ZLMEDIA_RTMP_PORT}"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# 全局配置实例
settings = Settings()
