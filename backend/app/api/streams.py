"""
视频流控制API
启动/停止视频流处理
架构: 手机RTMP推流 → ZLMediaKit → 后端RTSP拉流 → WebSocket → 前端展示
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings
from app.core.auth_utils import get_current_user
from app.models import SystemUser, EdgeDevice
from app.schemas import ResponseModel
from app.services.video_service import stream_manager

router = APIRouter()


def _build_rtsp_url(device: EdgeDevice) -> str:
    """根据设备信息构建RTSP拉流地址
    
    手机RTMP推流到ZLMediaKit后，ZLMediaKit会自动转换为RTSP流
    RTSP地址格式: rtsp://{host}:{port}/{app}/{stream_id}
    """
    if device.stream_url:
        # 如果设备已配置stream_url，直接使用
        return device.stream_url
    
    # 否则根据webrtc_stream_id自动构建RTSP地址
    stream_id = device.webrtc_stream_id or device.device_id
    return f"rtsp://{settings.ZLMEDIA_HOST}:{settings.ZLMEDIA_RTSP_PORT}/live/{stream_id}"


def _build_flv_url(device: EdgeDevice) -> str:
    """根据设备信息构建HTTP-fMP4拉流地址
    
    ZLMediaKit自动将RTMP流转为fMP4流（.live.mp4后缀）
    fMP4地址格式: http://{host}:{port}/{app}/{stream_id}.live.mp4
    """
    stream_id = device.webrtc_stream_id or device.device_id
    return f"http://{settings.ZLMEDIA_HOST}:{settings.ZLMEDIA_HTTP_PORT}/live/{stream_id}.live.mp4"


@router.get("/list")
async def list_streams(db: Session = Depends(get_db)):
    """获取所有设备的视频流状态"""
    devices = db.query(EdgeDevice).all()
    result = []
    
    for device in devices:
        rtsp_url = _build_rtsp_url(device)
        flv_url = _build_flv_url(device)
        stream_status = stream_manager.get_stream_status(device.device_id)
        
        result.append({
            "device_id": device.device_id,
            "device_name": device.device_name,
            "device_type": device.device_type,
            "ip_address": device.ip_address,
            "rtsp_url": rtsp_url,
            "flv_url": flv_url,
            "device_status": device.status,
            "stream_status": stream_status.get("status", "stopped") if stream_status else "stopped",
            "stream_info": stream_status
        })
    
    return ResponseModel(code=0, message="success", data=result)


@router.get("/active")
async def get_active_streams():
    """获取所有活跃的视频流"""
    all_status = stream_manager.get_all_stream_status()
    active_ids = stream_manager.get_all_active_streams()
    
    return ResponseModel(
        code=0,
        message="success",
        data={
            "active_count": len(active_ids),
            "active_ids": active_ids,
            "streams": all_status
        }
    )


@router.get("/{device_id}/status")
async def get_stream_status(device_id: str):
    """获取指定设备的视频流状态"""
    status = stream_manager.get_stream_status(device_id)
    
    if not status:
        return ResponseModel(
            code=0,
            message="流未启动",
            data={"device_id": device_id, "status": "stopped"}
        )
    
    return ResponseModel(code=0, message="success", data=status)


@router.post("/{device_id}/start")
async def start_video_stream(
    device_id: str,
    db: Session = Depends(get_db),
    current_user: SystemUser = Depends(get_current_user)
):
    """启动设备的视频流处理
    
    从数据库查询设备信息，构建RTSP拉流地址，启动视频处理
    """
    # 查询设备
    device = db.query(EdgeDevice).filter(
        EdgeDevice.device_id == device_id
    ).first()
    
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    
    # 构建RTSP拉流地址
    rtsp_url = _build_rtsp_url(device)
    flv_url = _build_flv_url(device)
    
    # 启动视频流（传入device_type以便AI推理选择正确的模型）
    stream_manager.start_stream(device_id, rtsp_url, target_fps=settings.TARGET_FPS, device_type=device.device_type)
    
    # 更新设备状态为在线
    device.status = "online"
    db.commit()
    
    return ResponseModel(
        code=0,
        message="视频流已启动",
        data={
            "device_id": device_id,
            "stream_url": rtsp_url,
            "flv_url": flv_url,
            "ws_url": f"/ws/video/{device_id}",
            "ws_detection_url": f"/ws/detection/{device_id}"
        }
    )


@router.post("/{device_id}/stop")
async def stop_video_stream(
    device_id: str,
    db: Session = Depends(get_db),
    current_user: SystemUser = Depends(get_current_user)
):
    """停止设备的视频流处理"""
    stream_manager.stop_stream(device_id)
    
    # 更新设备状态为离线
    device = db.query(EdgeDevice).filter(EdgeDevice.device_id == device_id).first()
    if device:
        device.status = "offline"
        db.commit()
    
    return ResponseModel(
        code=0,
        message="视频流已停止"
    )


@router.post("/start-all")
async def start_all_streams(
    db: Session = Depends(get_db),
    current_user: SystemUser = Depends(get_current_user)
):
    """启动所有在线设备的视频流"""
    # 查询所有在线设备
    devices = db.query(EdgeDevice).filter(
        EdgeDevice.status == 'online'
    ).all()
    
    started = []
    failed = []
    for device in devices:
        try:
            rtsp_url = _build_rtsp_url(device)
            stream_manager.start_stream(device.device_id, rtsp_url, target_fps=settings.TARGET_FPS, device_type=device.device_type)
            started.append(device.device_id)
        except Exception as e:
            failed.append({"device_id": device.device_id, "error": str(e)})
            
    return ResponseModel(
        code=0,
        message=f"已启动 {len(started)} 个视频流",
        data={"started": started, "failed": failed}
    )


@router.post("/stop-all")
async def stop_all_streams(
    current_user: SystemUser = Depends(get_current_user)
):
    """停止所有视频流"""
    stream_manager.stop_all()
    
    return ResponseModel(
        code=0,
        message="所有视频流已停止"
    )
