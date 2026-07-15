"""
Pydantic数据模型 v2.0
用于API请求和响应验证
"""
from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field


# ==================== 通用响应模型 ====================

class ResponseModel(BaseModel):
    """统一响应模型"""
    code: int = Field(default=0, description="状态码，0表示成功")
    message: str = Field(default="success", description="响应消息")
    data: Optional[Any] = Field(default=None, description="响应数据")


class PaginationModel(BaseModel):
    """分页模型"""
    total: int = Field(description="总记录数")
    page: int = Field(description="当前页码")
    page_size: int = Field(description="每页记录数")
    total_pages: int = Field(description="总页数")
    items: List[Any] = Field(description="数据列表")


# ==================== 用户相关 ====================

class UserLogin(BaseModel):
    """用户登录请求"""
    username: str = Field(description="用户名")
    password: str = Field(description="密码")


class UserInfo(BaseModel):
    """用户信息"""
    id: int
    username: str
    real_name: Optional[str]
    role: str
    is_active: bool
    last_login_time: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ==================== 设备相关 ====================

class DeviceCreate(BaseModel):
    """创建设备请求"""
    device_id: str = Field(description="设备ID")
    device_name: str = Field(description="设备名称")
    device_type: str = Field(default="camera", description="设备类型")
    ip_address: str = Field(description="IP地址")
    stream_url: str = Field(description="推流地址")
    webrtc_stream_id: Optional[str] = Field(None, description="WebRTC流ID")
    location: Optional[str] = Field(None, description="设备位置")
    description: Optional[str] = Field(None, description="设备描述")


class DeviceUpdate(BaseModel):
    """更新设备请求"""
    device_name: Optional[str] = None
    ip_address: Optional[str] = None
    stream_url: Optional[str] = None
    webrtc_stream_id: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


class DeviceInfo(BaseModel):
    """设备信息"""
    id: int
    device_id: str
    device_name: str
    device_type: str
    ip_address: str
    stream_url: str
    webrtc_stream_id: Optional[str]
    access_token: str
    status: str
    last_heartbeat: Optional[datetime]
    location: Optional[str]
    description: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ==================== 车牌识别相关 ====================

class PlateRecord(BaseModel):
    """车牌记录"""
    id: int
    plate_number: str
    confidence: float
    camera_id: str
    detect_time: datetime
    bbox_x: int
    bbox_y: int
    bbox_w: int
    bbox_h: int
    is_in_whitelist: bool
    snapshot_url: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class PlateRecognitionResult(BaseModel):
    """车牌识别结果"""
    plate_number: str
    confidence: float
    camera_id: str
    detect_time: datetime
    bbox: List[int] = Field(description="[x, y, w, h]")
    is_in_whitelist: bool


# ==================== 白名单相关 ====================

class WhitelistCreate(BaseModel):
    """创建白名单请求"""
    plate_number: str = Field(description="车牌号")
    owner_name: Optional[str] = Field(None, description="车主姓名")
    owner_phone: Optional[str] = Field(None, description="车主电话")
    vehicle_type: Optional[str] = Field(None, description="车辆类型")
    valid_from: datetime = Field(description="有效期开始")
    valid_to: datetime = Field(description="有效期结束")
    remark: Optional[str] = Field(None, description="备注")


class WhitelistUpdate(BaseModel):
    """更新白名单请求"""
    owner_name: Optional[str] = None
    owner_phone: Optional[str] = None
    vehicle_type: Optional[str] = None
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None
    status: Optional[int] = None
    remark: Optional[str] = None


class WhitelistInfo(BaseModel):
    """白名单信息"""
    id: int
    plate_number: str
    owner_name: Optional[str]
    owner_phone: Optional[str]
    vehicle_type: Optional[str]
    valid_from: datetime
    valid_to: datetime
    status: int
    remark: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ==================== 违停相关 ====================

class ParkingZoneCreate(BaseModel):
    """创建禁停区域请求"""
    zone_name: str = Field(description="区域名称")
    camera_id: str = Field(description="关联摄像头ID")
    polygon: List[List[float]] = Field(description="多边形顶点坐标(0~1比例)，如[[0.1,0.2],[0.3,0.4],...]")
    color: Optional[str] = Field("#FF0000", description="区域显示颜色")
    threshold_seconds: Optional[int] = Field(30, description="违停阈值(秒)")


class ParkingZoneUpdate(BaseModel):
    """更新禁停区域请求"""
    zone_name: Optional[str] = None
    polygon: Optional[List[List[float]]] = None
    color: Optional[str] = None
    threshold_seconds: Optional[int] = None
    is_active: Optional[bool] = None


class ParkingZoneInfo(BaseModel):
    """禁停区域信息"""
    id: int
    zone_id: str
    zone_name: str
    camera_id: str
    polygon: Any  # JSON解析后的列表
    color: str
    threshold_seconds: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ParkingEvent(BaseModel):
    """违停事件"""
    id: int
    track_id: Optional[str]
    plate_number: Optional[str]
    camera_id: str
    zone_id: Optional[str]
    enter_time: datetime
    leave_time: Optional[datetime]
    duration_seconds: int
    threshold_seconds: int
    is_violation: bool
    position_x: Optional[int]
    position_y: Optional[int]
    snapshot_url: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ==================== 异常检测相关 ====================

class AnomalyEvent(BaseModel):
    """异常事件"""
    id: int
    anomaly_type: str
    anomaly_type_label: Optional[str]
    camera_id: str
    detect_time: datetime
    confidence: float
    bbox_x: Optional[int]
    bbox_y: Optional[int]
    bbox_w: Optional[int]
    bbox_h: Optional[int]
    position_x: Optional[int]
    position_y: Optional[int]
    snapshot_url: Optional[str]
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# ==================== 告警相关 ====================

class AlertInfo(BaseModel):
    """告警信息"""
    id: int
    alert_type: str
    alert_type_label: Optional[str]
    source_type: Optional[str]
    source_id: Optional[int]
    camera_id: str
    plate_number: Optional[str]
    track_id: Optional[str]
    alert_time: datetime
    alert_level: int
    position_x: Optional[int]
    position_y: Optional[int]
    description: Optional[str]
    snapshot_url: Optional[str]
    status: str
    confirmed_by: Optional[str]
    confirmed_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True


class AlertConfirm(BaseModel):
    """确认告警请求"""
    action: str = Field(description="操作：confirm/ignore")
    operator: str = Field(description="操作人")


# ==================== 拥堵相关 ====================

class CongestionStat(BaseModel):
    """拥堵统计"""
    id: int
    camera_id: str
    total_vehicles: int
    avg_density: float
    congestion_level: int
    stat_time: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True


class CongestionHeatmap(BaseModel):
    """拥堵热力图"""
    camera_id: str
    grid_rows: int
    grid_cols: int
    grid: List[List[Dict[str, Any]]]
    stat_time: datetime


# ==================== 系统配置相关 ====================

class SystemConfigItem(BaseModel):
    """系统配置项"""
    id: int
    config_key: str
    config_value: str
    config_type: str
    config_group: str
    description: Optional[str]
    is_editable: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class SystemConfigUpdate(BaseModel):
    """更新系统配置请求"""
    config_key: str
    config_value: str
    operator: str


# ==================== 模型版本相关 ====================

class ModelVersionInfo(BaseModel):
    """模型版本信息"""
    id: int
    model_id: str
    model_name: str
    model_type: str
    version: str
    file_path: str
    file_size_mb: Optional[float]
    is_active: bool
    status: str
    description: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ModelSwitch(BaseModel):
    """模型切换请求"""
    model_id: str = Field(description="要激活的模型ID")
    operator: str = Field(description="操作人")


# ==================== 系统状态相关 ====================

class SystemStatus(BaseModel):
    """系统状态"""
    cpu_usage: float
    gpu_usage: Optional[float]
    memory_usage: float
    disk_usage: Optional[float]
    stream: Dict[str, Any]
    uptime_seconds: int
    timestamp: datetime


# ==================== WebSocket消息 ====================

class WSMessage(BaseModel):
    """WebSocket消息"""
    type: str = Field(description="消息类型：frame/alert/heatmap/status")
    timestamp: datetime = Field(description="时间戳")
    camera_id: Optional[str] = Field(None, description="摄像头ID")
    data: Any = Field(description="消息数据")
