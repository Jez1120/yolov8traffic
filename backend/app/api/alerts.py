"""
告警管理API
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime

from app.core.database import get_db
from app.core.auth_utils import get_current_user
from app.models import SystemUser, Alert
from app.schemas import ResponseModel, AlertInfo, AlertConfirm

router = APIRouter()


@router.get("/")
async def get_alerts(
    status: Optional[str] = Query(None, description="告警状态筛选"),
    alert_type: Optional[str] = Query(None, description="告警类型筛选"),
    camera_id: Optional[str] = Query(None, description="摄像头ID筛选"),
    limit: int = Query(50, description="返回数量限制"),
    db: Session = Depends(get_db)
):
    """获取告警列表"""
    query = db.query(Alert)
    
    if status:
        query = query.filter(Alert.status == status)
    
    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)
    
    if camera_id:
        query = query.filter(Alert.camera_id == camera_id)
    
    alerts = query.order_by(Alert.alert_time.desc()).limit(limit).all()
    
    return ResponseModel(
        code=0,
        message="success",
        data=[AlertInfo.model_validate(alert) for alert in alerts]
    )


@router.get("/{alert_id}")
async def get_alert(
    alert_id: int,
    db: Session = Depends(get_db)
):
    """获取告警详情"""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    
    if not alert:
        raise HTTPException(status_code=404, detail="告警不存在")
    
    return ResponseModel(
        code=0,
        message="success",
        data=AlertInfo.model_validate(alert)
    )


@router.post("/{alert_id}/confirm")
async def confirm_alert(
    alert_id: int,
    confirm_data: AlertConfirm,
    db: Session = Depends(get_db),
    current_user: SystemUser = Depends(get_current_user)
):
    """确认/忽略告警"""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    
    if not alert:
        raise HTTPException(status_code=404, detail="告警不存在")
    
    # 从认证token获取操作人，而非请求体
    operator = current_user.username
    
    if confirm_data.action == "confirm":
        alert.status = "confirmed"
        alert.confirmed_by = operator
        alert.confirmed_at = datetime.now()
    elif confirm_data.action == "ignore":
        alert.status = "ignored"
        alert.confirmed_by = operator
        alert.confirmed_at = datetime.now()
    else:
        raise HTTPException(status_code=400, detail="无效的操作")
    
    db.commit()
    db.refresh(alert)
    
    return ResponseModel(
        code=0,
        message="操作成功",
        data=AlertInfo.model_validate(alert)
    )


@router.get("/stats/today")
async def get_today_stats(
    db: Session = Depends(get_db)
):
    """获取今日告警统计"""
    today = datetime.now().date()
    start_time = datetime.combine(today, datetime.min.time())
    end_time = datetime.combine(today, datetime.max.time())
    
    # 今日总数
    total = db.query(Alert).filter(
        Alert.alert_time >= start_time,
        Alert.alert_time <= end_time
    ).count()
    
    # 各状态数量
    pending = db.query(Alert).filter(
        Alert.alert_time >= start_time,
        Alert.alert_time <= end_time,
        Alert.status == "pending"
    ).count()
    
    confirmed = db.query(Alert).filter(
        Alert.alert_time >= start_time,
        Alert.alert_time <= end_time,
        Alert.status == "confirmed"
    ).count()
    
    ignored = db.query(Alert).filter(
        Alert.alert_time >= start_time,
        Alert.alert_time <= end_time,
        Alert.status == "ignored"
    ).count()
    
    return ResponseModel(
        code=0,
        message="success",
        data={
            "total": total,
            "pending": pending,
            "confirmed": confirmed,
            "ignored": ignored,
            "date": today.isoformat()
        }
    )
