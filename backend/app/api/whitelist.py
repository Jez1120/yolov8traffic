"""
白名单管理API
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from sqlalchemy import func

from app.core.database import get_db
from app.core.auth_utils import get_current_user
from app.models import SystemUser, WhitelistVehicle
from app.schemas import (
    ResponseModel,
    WhitelistCreate,
    WhitelistUpdate,
    WhitelistInfo
)

router = APIRouter()


@router.get("/")
async def get_whitelist(
    plate_number: Optional[str] = Query(None, description="车牌号搜索"),
    status: Optional[int] = Query(None, description="状态筛选"),
    db: Session = Depends(get_db)
):
    """获取白名单列表"""
    query = db.query(WhitelistVehicle)
    
    if plate_number:
        query = query.filter(WhitelistVehicle.plate_number.like(f"%{plate_number}%"))
    if status is not None:
        query = query.filter(WhitelistVehicle.status == status)
    
    vehicles = query.order_by(WhitelistVehicle.created_at.desc()).all()
    
    return ResponseModel(
        code=0,
        message="success",
        data=[WhitelistInfo.model_validate(v) for v in vehicles]
    )


@router.get("/stats/summary")
async def get_whitelist_stats(db: Session = Depends(get_db)):
    """获取白名单统计摘要"""
    now = datetime.now()
    
    total = db.query(WhitelistVehicle).count()
    active = db.query(WhitelistVehicle).filter(WhitelistVehicle.status == 1).count()
    inactive = db.query(WhitelistVehicle).filter(WhitelistVehicle.status == 0).count()
    valid_now = db.query(WhitelistVehicle).filter(
        WhitelistVehicle.status == 1,
        WhitelistVehicle.valid_from <= now,
        WhitelistVehicle.valid_to >= now
    ).count()
    expired = db.query(WhitelistVehicle).filter(
        WhitelistVehicle.valid_to < now
    ).count()
    
    # 车辆类型分布
    type_rows = db.query(
        WhitelistVehicle.vehicle_type,
        func.count(WhitelistVehicle.id)
    ).group_by(WhitelistVehicle.vehicle_type).all()
    type_distribution = {row[0] or "未分类": row[1] for row in type_rows}
    
    return ResponseModel(
        code=0,
        message="success",
        data={
            "total": total,
            "active": active,
            "inactive": inactive,
            "valid_now": valid_now,
            "expired": expired,
            "type_distribution": type_distribution
        }
    )


@router.get("/{vehicle_id}")
async def get_whitelist_vehicle(
    vehicle_id: int,
    db: Session = Depends(get_db)
):
    """获取白名单车辆详情"""
    vehicle = db.query(WhitelistVehicle).filter(WhitelistVehicle.id == vehicle_id).first()
    
    if not vehicle:
        raise HTTPException(status_code=404, detail="车辆不在白名单中")
    
    return ResponseModel(
        code=0,
        message="success",
        data=WhitelistInfo.model_validate(vehicle)
    )


@router.post("/")
async def create_whitelist_vehicle(
    vehicle_data: WhitelistCreate,
    db: Session = Depends(get_db),
    current_user: SystemUser = Depends(get_current_user)
):
    """添加白名单车辆"""
    existing = db.query(WhitelistVehicle).filter(
        WhitelistVehicle.plate_number == vehicle_data.plate_number
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="车牌号已存在")
    
    vehicle = WhitelistVehicle(**vehicle_data.model_dump())
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    
    return ResponseModel(
        code=0,
        message="白名单添加成功",
        data=WhitelistInfo.model_validate(vehicle)
    )


@router.put("/{vehicle_id}")
async def update_whitelist_vehicle(
    vehicle_id: int,
    vehicle_data: WhitelistUpdate,
    db: Session = Depends(get_db),
    current_user: SystemUser = Depends(get_current_user)
):
    """更新白名单车辆"""
    vehicle = db.query(WhitelistVehicle).filter(WhitelistVehicle.id == vehicle_id).first()
    
    if not vehicle:
        raise HTTPException(status_code=404, detail="车辆不在白名单中")
    
    update_data = vehicle_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(vehicle, key, value)
    
    db.commit()
    db.refresh(vehicle)
    
    return ResponseModel(
        code=0,
        message="白名单更新成功",
        data=WhitelistInfo.model_validate(vehicle)
    )


@router.delete("/{vehicle_id}")
async def delete_whitelist_vehicle(
    vehicle_id: int,
    db: Session = Depends(get_db),
    current_user: SystemUser = Depends(get_current_user)
):
    """删除白名单车辆"""
    vehicle = db.query(WhitelistVehicle).filter(WhitelistVehicle.id == vehicle_id).first()
    
    if not vehicle:
        raise HTTPException(status_code=404, detail="车辆不在白名单中")
    
    db.delete(vehicle)
    db.commit()
    
    return ResponseModel(code=0, message="白名单删除成功")


@router.get("/check/{plate_number}")
async def check_whitelist(
    plate_number: str,
    db: Session = Depends(get_db)
):
    """检查车辆是否在白名单中"""
    now = datetime.now()
    
    vehicle = db.query(WhitelistVehicle).filter(
        WhitelistVehicle.plate_number == plate_number,
        WhitelistVehicle.status == 1,
        WhitelistVehicle.valid_from <= now,
        WhitelistVehicle.valid_to >= now
    ).first()
    
    return ResponseModel(
        code=0,
        message="success",
        data={
            "is_in_whitelist": vehicle is not None,
            "vehicle_info": WhitelistInfo.model_validate(vehicle) if vehicle else None
        }
    )
