"""
车牌识别API
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timedelta

from app.core.database import get_db
from app.models import PlateRecord, WhitelistVehicle
from app.schemas import ResponseModel, PlateRecord as PlateRecordSchema

router = APIRouter()


@router.get("/")
async def get_plate_records(
    camera_id: Optional[str] = Query(None, description="摄像头ID筛选"),
    plate_number: Optional[str] = Query(None, description="车牌号筛选"),
    start_time: Optional[str] = Query(None, description="开始时间"),
    end_time: Optional[str] = Query(None, description="结束时间"),
    limit: int = Query(50, description="返回数量限制"),
    db: Session = Depends(get_db)
):
    """获取车牌记录列表"""
    query = db.query(PlateRecord)
    
    if camera_id:
        query = query.filter(PlateRecord.camera_id == camera_id)
    
    if plate_number:
        query = query.filter(PlateRecord.plate_number.like(f"%{plate_number}%"))
    
    if start_time:
        query = query.filter(PlateRecord.detect_time >= datetime.fromisoformat(start_time))
    
    if end_time:
        query = query.filter(PlateRecord.detect_time <= datetime.fromisoformat(end_time))
    
    records = query.order_by(PlateRecord.detect_time.desc()).limit(limit).all()
    
    return ResponseModel(
        code=0,
        message="success",
        data=[PlateRecordSchema.model_validate(record) for record in records]
    )


@router.get("/{record_id}")
async def get_plate_record(
    record_id: int,
    db: Session = Depends(get_db)
):
    """获取车牌记录详情"""
    record = db.query(PlateRecord).filter(PlateRecord.id == record_id).first()
    
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    
    return ResponseModel(
        code=0,
        message="success",
        data=PlateRecordSchema.model_validate(record)
    )


@router.get("/stats/today")
async def get_today_stats(
    db: Session = Depends(get_db)
):
    """获取今日统计"""
    today = datetime.now().date()
    start_time = datetime.combine(today, datetime.min.time())
    end_time = datetime.combine(today, datetime.max.time())
    
    # 今日总数
    total = db.query(PlateRecord).filter(
        PlateRecord.detect_time >= start_time,
        PlateRecord.detect_time <= end_time
    ).count()
    
    # 白名单车辆数
    whitelist_count = db.query(PlateRecord).filter(
        PlateRecord.detect_time >= start_time,
        PlateRecord.detect_time <= end_time,
        PlateRecord.is_in_whitelist == True
    ).count()
    
    return ResponseModel(
        code=0,
        message="success",
        data={
            "total": total,
            "whitelist_count": whitelist_count,
            "non_whitelist_count": total - whitelist_count,
            "date": today.isoformat()
        }
    )


@router.get("/whitelist/check/{plate_number}")
async def check_whitelist(
    plate_number: str,
    db: Session = Depends(get_db)
):
    """检查车牌是否在白名单中"""
    vehicle = db.query(WhitelistVehicle).filter(
        WhitelistVehicle.plate_number == plate_number,
        WhitelistVehicle.status == 1
    ).first()
    
    now = datetime.now()
    is_valid = False
    
    if vehicle:
        if vehicle.valid_from <= now <= vehicle.valid_to:
            is_valid = True
    
    return ResponseModel(
        code=0,
        message="success",
        data={
            "plate_number": plate_number,
            "is_in_whitelist": vehicle is not None,
            "is_valid": is_valid,
            "vehicle_info": {
                "owner_name": vehicle.owner_name if vehicle else None,
                "owner_phone": vehicle.owner_phone if vehicle else None,
                "vehicle_type": vehicle.vehicle_type if vehicle else None
            } if vehicle else None
        }
    )
