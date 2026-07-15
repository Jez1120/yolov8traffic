"""
设备管理API
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
import secrets

from app.core.database import get_db
from app.core.auth_utils import get_current_user
from app.models import SystemUser, EdgeDevice
from app.schemas import ResponseModel, DeviceCreate, DeviceUpdate, DeviceInfo

router = APIRouter()


@router.get("/")
async def get_devices(
    status: Optional[str] = Query(None, description="设备状态筛选"),
    db: Session = Depends(get_db)
):
    """获取设备列表"""
    query = db.query(EdgeDevice)
    
    if status:
        query = query.filter(EdgeDevice.status == status)
    
    devices = query.all()
    
    return ResponseModel(
        code=0,
        message="success",
        data=[DeviceInfo.model_validate(device) for device in devices]
    )


@router.get("/{device_id}")
async def get_device(
    device_id: str,
    db: Session = Depends(get_db)
):
    """获取设备详情"""
    device = db.query(EdgeDevice).filter(EdgeDevice.device_id == device_id).first()
    
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    
    return ResponseModel(
        code=0,
        message="success",
        data=DeviceInfo.model_validate(device)
    )


@router.post("/")
async def create_device(
    device_data: DeviceCreate,
    db: Session = Depends(get_db),
    current_user: SystemUser = Depends(get_current_user)
):
    """创建设备"""
    # 检查设备ID是否已存在
    existing = db.query(EdgeDevice).filter(
        EdgeDevice.device_id == device_data.device_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="设备ID已存在")
    
    # 创建设备
    device = EdgeDevice(
        device_id=device_data.device_id,
        device_name=device_data.device_name,
        device_type=device_data.device_type,
        ip_address=device_data.ip_address,
        stream_url=device_data.stream_url,
        webrtc_stream_id=device_data.webrtc_stream_id,
        location=device_data.location,
        description=device_data.description,
        access_token=secrets.token_hex(16),
        status="offline"
    )
    
    db.add(device)
    db.commit()
    db.refresh(device)
    
    return ResponseModel(
        code=0,
        message="设备创建成功",
        data=DeviceInfo.model_validate(device)
    )


@router.put("/{device_id}")
async def update_device(
    device_id: str,
    device_data: DeviceUpdate,
    db: Session = Depends(get_db),
    current_user: SystemUser = Depends(get_current_user)
):
    """更新设备"""
    device = db.query(EdgeDevice).filter(EdgeDevice.device_id == device_id).first()
    
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    
    # 更新字段
    update_data = device_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(device, key, value)
    
    device.updated_at = datetime.now()
    db.commit()
    db.refresh(device)
    
    return ResponseModel(
        code=0,
        message="设备更新成功",
        data=DeviceInfo.model_validate(device)
    )


@router.delete("/{device_id}")
async def delete_device(
    device_id: str,
    db: Session = Depends(get_db),
    current_user: SystemUser = Depends(get_current_user)
):
    """删除设备"""
    device = db.query(EdgeDevice).filter(EdgeDevice.device_id == device_id).first()
    
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    
    db.delete(device)
    db.commit()
    
    return ResponseModel(
        code=0,
        message="设备删除成功"
    )
