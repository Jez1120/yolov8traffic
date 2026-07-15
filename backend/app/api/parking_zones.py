"""
禁停区域管理API
支持禁停区域的增删改查，多边形坐标按0~1比例存储
"""
import json
import uuid
from fastapi import APIRouter, HTTPException, Depends
from loguru import logger
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import ParkingZone
from app.schemas.schemas import (
    ParkingZoneCreate, ParkingZoneUpdate, ParkingZoneInfo, ResponseModel
)
from app.services.model_service import model_manager

router = APIRouter()


@router.get("", response_model=ResponseModel)
async def get_parking_zones(
    camera_id: str = None,
    is_active: bool = None,
    db: Session = Depends(get_db)
):
    """获取禁停区域列表，可按摄像头ID和启用状态筛选"""
    query = db.query(ParkingZone)
    if camera_id:
        query = query.filter(ParkingZone.camera_id == camera_id)
    if is_active is not None:
        query = query.filter(ParkingZone.is_active == is_active)
    
    zones = query.order_by(ParkingZone.created_at.desc()).all()
    
    result = []
    for z in zones:
        zone_dict = {
            "id": z.id,
            "zone_id": z.zone_id,
            "zone_name": z.zone_name,
            "camera_id": z.camera_id,
            "polygon": json.loads(z.polygon) if z.polygon else [],
            "color": z.color or "#FF0000",
            "threshold_seconds": z.threshold_seconds or 30,
            "is_active": z.is_active,
            "created_at": z.created_at,
            "updated_at": z.updated_at,
        }
        result.append(zone_dict)
    
    return ResponseModel(data=result)


@router.get("/{zone_id}", response_model=ResponseModel)
async def get_parking_zone(zone_id: str, db: Session = Depends(get_db)):
    """获取单个禁停区域详情"""
    zone = db.query(ParkingZone).filter(ParkingZone.zone_id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="禁停区域不存在")
    
    return ResponseModel(data={
        "id": zone.id,
        "zone_id": zone.zone_id,
        "zone_name": zone.zone_name,
        "camera_id": zone.camera_id,
        "polygon": json.loads(zone.polygon) if zone.polygon else [],
        "color": zone.color or "#FF0000",
        "threshold_seconds": zone.threshold_seconds or 30,
        "is_active": zone.is_active,
        "created_at": zone.created_at,
        "updated_at": zone.updated_at,
    })


@router.post("", response_model=ResponseModel)
async def create_parking_zone(
    data: ParkingZoneCreate,
    db: Session = Depends(get_db)
):
    """创建禁停区域"""
    # 校验多边形：至少3个顶点
    if len(data.polygon) < 3:
        raise HTTPException(status_code=400, detail="多边形至少需要3个顶点")
    
    # 校验坐标范围
    for point in data.polygon:
        if len(point) != 2:
            raise HTTPException(status_code=400, detail="每个顶点必须包含x,y两个坐标值")
        if not (0 <= point[0] <= 1 and 0 <= point[1] <= 1):
            raise HTTPException(status_code=400, detail="坐标值必须在0~1范围内（表示画面比例）")
    
    zone_id = f"zone_{uuid.uuid4().hex[:8]}"
    
    zone = ParkingZone(
        zone_id=zone_id,
        zone_name=data.zone_name,
        camera_id=data.camera_id,
        polygon=json.dumps(data.polygon),
        color=data.color or "#FF0000",
        threshold_seconds=data.threshold_seconds or 30,
        is_active=True,
    )
    db.add(zone)
    db.commit()
    db.refresh(zone)
    
    logger.info(f"创建禁停区域: {zone_id} ({data.zone_name}), 摄像头: {data.camera_id}, 顶点数: {len(data.polygon)}")
    
    model_manager.reload_parking_zones(data.camera_id)
    
    return ResponseModel(data={
        "zone_id": zone.zone_id,
        "zone_name": zone.zone_name,
        "camera_id": zone.camera_id,
        "polygon": data.polygon,
        "color": zone.color,
        "threshold_seconds": zone.threshold_seconds,
    })


@router.put("/{zone_id}", response_model=ResponseModel)
async def update_parking_zone(
    zone_id: str,
    data: ParkingZoneUpdate,
    db: Session = Depends(get_db)
):
    """更新禁停区域"""
    zone = db.query(ParkingZone).filter(ParkingZone.zone_id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="禁停区域不存在")
    
    if data.zone_name is not None:
        zone.zone_name = data.zone_name
    if data.polygon is not None:
        if len(data.polygon) < 3:
            raise HTTPException(status_code=400, detail="多边形至少需要3个顶点")
        for point in data.polygon:
            if len(point) != 2 or not (0 <= point[0] <= 1 and 0 <= point[1] <= 1):
                raise HTTPException(status_code=400, detail="坐标格式错误或超出范围")
        zone.polygon = json.dumps(data.polygon)
    if data.color is not None:
        zone.color = data.color
    if data.threshold_seconds is not None:
        zone.threshold_seconds = data.threshold_seconds
    if data.is_active is not None:
        zone.is_active = data.is_active
    
    db.commit()
    logger.info(f"更新禁停区域: {zone_id}")
    
    model_manager.reload_parking_zones(zone.camera_id)
    
    return ResponseModel(data={"zone_id": zone_id})


@router.delete("/{zone_id}", response_model=ResponseModel)
async def delete_parking_zone(zone_id: str, db: Session = Depends(get_db)):
    """删除禁停区域"""
    zone = db.query(ParkingZone).filter(ParkingZone.zone_id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="禁停区域不存在")
    
    db.delete(zone)
    db.commit()
    logger.info(f"删除禁停区域: {zone_id}")
    
    model_manager.reload_parking_zones(zone.camera_id)
    
    return ResponseModel(data={"zone_id": zone_id})
