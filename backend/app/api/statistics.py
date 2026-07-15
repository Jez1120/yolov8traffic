"""
数据统计API
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, case, cast, Date
from datetime import datetime, timedelta
from typing import Optional

from app.core.database import get_db
from app.models import PlateRecord, WhitelistVehicle, Alert, ParkingEvent, AnomalyEvent, CongestionStat
from app.schemas import ResponseModel

router = APIRouter()


@router.get("/overview")
async def get_overview(db: Session = Depends(get_db)):
    now = datetime.now()
    today_start = datetime.combine(now.date(), datetime.min.time())
    today_end = datetime.combine(now.date(), datetime.max.time())
    
    today_plates = db.query(PlateRecord).filter(
        PlateRecord.detect_time >= today_start,
        PlateRecord.detect_time <= today_end
    ).count()
    
    today_whitelist = db.query(PlateRecord).filter(
        PlateRecord.detect_time >= today_start,
        PlateRecord.detect_time <= today_end,
        PlateRecord.is_in_whitelist == True
    ).count()
    
    today_alerts = db.query(Alert).filter(
        Alert.alert_time >= today_start,
        Alert.alert_time <= today_end
    ).count()
    
    today_pending = db.query(Alert).filter(
        Alert.alert_time >= today_start,
        Alert.alert_time <= today_end,
        Alert.status == "pending"
    ).count()
    
    whitelist_total = db.query(WhitelistVehicle).filter(
        WhitelistVehicle.status == 1
    ).count()
    
    today_parking = db.query(ParkingEvent).filter(
        ParkingEvent.created_at >= today_start,
        ParkingEvent.created_at <= today_end,
        ParkingEvent.is_violation == True
    ).count()
    
    today_anomaly = db.query(AnomalyEvent).filter(
        AnomalyEvent.detect_time >= today_start,
        AnomalyEvent.detect_time <= today_end
    ).count()
    
    return ResponseModel(
        code=0, message="success",
        data={
            "today_plates": today_plates,
            "today_whitelist": today_whitelist,
            "today_non_whitelist": today_plates - today_whitelist,
            "today_alerts": today_alerts,
            "today_pending": today_pending,
            "whitelist_total": whitelist_total,
            "today_parking": today_parking,
            "today_anomaly": today_anomaly
        }
    )


@router.get("/plate/trend")
async def get_plate_trend(
    days: int = Query(7, description="查询最近N天"),
    db: Session = Depends(get_db)
):
    now = datetime.now()
    start_date = now - timedelta(days=days)
    
    rows = db.query(
        cast(PlateRecord.detect_time, Date).label('date'),
        func.count(PlateRecord.id).label('total'),
        func.sum(case((PlateRecord.is_in_whitelist == True, 1), else_=0)).label('whitelist_count')
    ).filter(
        PlateRecord.detect_time >= start_date
    ).group_by(
        cast(PlateRecord.detect_time, Date)
    ).all()
    
    date_map = {row.date: {"total": row.total, "whitelist_count": int(row.whitelist_count or 0)} for row in rows}
    
    results = []
    for i in range(days):
        day = (now - timedelta(days=days - 1 - i)).date()
        data = date_map.get(day, {"total": 0, "whitelist_count": 0})
        results.append({
            "date": day.isoformat(),
            "total": data["total"],
            "whitelist_count": data["whitelist_count"],
            "non_whitelist_count": data["total"] - data["whitelist_count"]
        })
    
    return ResponseModel(code=0, message="success", data=results)


@router.get("/alert/trend")
async def get_alert_trend(
    days: int = Query(7, description="查询最近N天"),
    db: Session = Depends(get_db)
):
    now = datetime.now()
    start_date = now - timedelta(days=days)
    
    rows = db.query(
        cast(Alert.alert_time, Date).label('date'),
        func.count(Alert.id).label('total'),
        func.sum(case((Alert.status == 'pending', 1), else_=0)).label('pending'),
        func.sum(case((Alert.status == 'confirmed', 1), else_=0)).label('confirmed'),
        func.sum(case((Alert.status == 'ignored', 1), else_=0)).label('ignored')
    ).filter(
        Alert.alert_time >= start_date
    ).group_by(
        cast(Alert.alert_time, Date)
    ).all()
    
    date_map = {
        row.date: {
            "total": row.total,
            "pending": int(row.pending or 0),
            "confirmed": int(row.confirmed or 0),
            "ignored": int(row.ignored or 0)
        } for row in rows
    }
    
    results = []
    for i in range(days):
        day = (now - timedelta(days=days - 1 - i)).date()
        data = date_map.get(day, {"total": 0, "pending": 0, "confirmed": 0, "ignored": 0})
        results.append({"date": day.isoformat(), **data})
    
    return ResponseModel(code=0, message="success", data=results)


@router.get("/alert/type-distribution")
async def get_alert_type_distribution(
    days: int = Query(30, description="查询最近N天"),
    db: Session = Depends(get_db)
):
    now = datetime.now()
    start_date = now - timedelta(days=days)
    
    rows = db.query(
        Alert.alert_type,
        func.count(Alert.id)
    ).filter(
        Alert.alert_time >= start_date
    ).group_by(Alert.alert_type).all()
    
    distribution = {row[0]: row[1] for row in rows}
    
    return ResponseModel(code=0, message="success", data=distribution)


@router.get("/plate/hourly")
async def get_plate_hourly(db: Session = Depends(get_db)):
    now = datetime.now()
    today_start = datetime.combine(now.date(), datetime.min.time())
    today_end = datetime.combine(now.date(), datetime.max.time())
    
    rows = db.query(
        func.extract('hour', PlateRecord.detect_time).label('hour'),
        func.count(PlateRecord.id).label('count')
    ).filter(
        PlateRecord.detect_time >= today_start,
        PlateRecord.detect_time <= today_end
    ).group_by(
        func.extract('hour', PlateRecord.detect_time)
    ).all()
    
    hourly = [{"hour": int(row[0]), "count": row[1]} for row in rows]
    hour_map = {h["hour"]: h["count"] for h in hourly}
    result = [{"hour": h, "count": hour_map.get(h, 0)} for h in range(24)]
    
    return ResponseModel(code=0, message="success", data=result)


@router.get("/whitelist/summary")
async def get_whitelist_summary(db: Session = Depends(get_db)):
    now = datetime.now()
    
    valid_now = db.query(WhitelistVehicle).filter(
        WhitelistVehicle.status == 1,
        WhitelistVehicle.valid_from <= now,
        WhitelistVehicle.valid_to >= now
    ).count()
    
    expired = db.query(WhitelistVehicle).filter(
        WhitelistVehicle.valid_to < now
    ).count()
    
    inactive = db.query(WhitelistVehicle).filter(
        WhitelistVehicle.status == 0
    ).count()
    
    type_rows = db.query(
        WhitelistVehicle.vehicle_type,
        func.count(WhitelistVehicle.id)
    ).group_by(WhitelistVehicle.vehicle_type).all()
    type_distribution = {row[0] or "未分类": row[1] for row in type_rows}
    
    return ResponseModel(
        code=0, message="success",
        data={
            "valid_now": valid_now,
            "expired": expired,
            "inactive": inactive,
            "type_distribution": type_distribution
        }
    )


@router.get("/parking/summary")
async def get_parking_summary(
    days: int = Query(7, description="查询最近N天"),
    db: Session = Depends(get_db)
):
    now = datetime.now()
    start_date = now - timedelta(days=days)
    
    total = db.query(ParkingEvent).filter(
        ParkingEvent.created_at >= start_date
    ).count()
    
    violations = db.query(ParkingEvent).filter(
        ParkingEvent.created_at >= start_date,
        ParkingEvent.is_violation == True
    ).count()
    
    daily_rows = db.query(
        cast(ParkingEvent.created_at, Date).label('date'),
        func.count(ParkingEvent.id).label('count')
    ).filter(
        ParkingEvent.created_at >= start_date,
        ParkingEvent.is_violation == True
    ).group_by(
        cast(ParkingEvent.created_at, Date)
    ).all()
    
    date_map = {row.date: row.count for row in daily_rows}
    
    daily = []
    for i in range(days):
        day = (now - timedelta(days=days - 1 - i)).date()
        daily.append({"date": day.isoformat(), "count": date_map.get(day, 0)})
    
    return ResponseModel(
        code=0, message="success",
        data={"total": total, "violations": violations, "daily": daily}
    )


@router.get("/anomaly/summary")
async def get_anomaly_summary(
    days: int = Query(7, description="查询最近N天"),
    db: Session = Depends(get_db)
):
    now = datetime.now()
    start_date = now - timedelta(days=days)
    
    total = db.query(AnomalyEvent).filter(
        AnomalyEvent.detect_time >= start_date
    ).count()
    
    type_rows = db.query(
        AnomalyEvent.anomaly_type,
        func.count(AnomalyEvent.id)
    ).filter(
        AnomalyEvent.detect_time >= start_date
    ).group_by(AnomalyEvent.anomaly_type).all()
    type_distribution = {row[0]: row[1] for row in type_rows}
    
    daily_rows = db.query(
        cast(AnomalyEvent.detect_time, Date).label('date'),
        func.count(AnomalyEvent.id).label('count')
    ).filter(
        AnomalyEvent.detect_time >= start_date
    ).group_by(
        cast(AnomalyEvent.detect_time, Date)
    ).all()
    
    date_map = {row.date: row.count for row in daily_rows}
    
    daily = []
    for i in range(days):
        day = (now - timedelta(days=days - 1 - i)).date()
        daily.append({"date": day.isoformat(), "count": date_map.get(day, 0)})
    
    return ResponseModel(
        code=0, message="success",
        data={"total": total, "type_distribution": type_distribution, "daily": daily}
    )


@router.get("/congestion/trend")
async def get_congestion_trend(
    days: int = Query(7, description="查询最近N天"),
    db: Session = Depends(get_db)
):
    now = datetime.now()
    start_date = now - timedelta(days=days)
    
    daily_rows = db.query(
        cast(CongestionStat.stat_time, Date).label('date'),
        func.avg(CongestionStat.total_vehicles).label('avg_vehicles'),
        func.max(CongestionStat.total_vehicles).label('max_vehicles'),
        func.avg(CongestionStat.congestion_level).label('avg_level')
    ).filter(
        CongestionStat.stat_time >= start_date
    ).group_by(
        cast(CongestionStat.stat_time, Date)
    ).all()
    
    date_map = {row.date: {
        "avg_vehicles": round(float(row.avg_vehicles or 0), 1),
        "max_vehicles": int(row.max_vehicles or 0),
        "avg_level": round(float(row.avg_level or 0), 2)
    } for row in daily_rows}
    
    results = []
    for i in range(days):
        day = (now - timedelta(days=days - 1 - i)).date()
        data = date_map.get(day, {"avg_vehicles": 0, "max_vehicles": 0, "avg_level": 0})
        results.append({"date": day.isoformat(), **data})
    
    return ResponseModel(code=0, message="success", data=results)


@router.get("/anomaly/distribution")
async def get_anomaly_distribution(
    days: int = Query(30, description="查询最近N天"),
    db: Session = Depends(get_db)
):
    now = datetime.now()
    start_date = now - timedelta(days=days)
    
    rows = db.query(
        AnomalyEvent.anomaly_type,
        AnomalyEvent.position_x,
        AnomalyEvent.position_y,
        AnomalyEvent.affected_lane,
        AnomalyEvent.camera_id
    ).filter(
        AnomalyEvent.detect_time >= start_date,
        AnomalyEvent.position_x != None,
        AnomalyEvent.position_y != None
    ).all()
    
    points = []
    for r in rows:
        points.append({
            "type": r.anomaly_type,
            "x": r.position_x,
            "y": r.position_y,
            "lane": r.affected_lane,
            "camera": r.camera_id
        })
    
    type_count = {}
    for p in points:
        type_count[p["type"]] = type_count.get(p["type"], 0) + 1
    
    lane_count = {}
    for p in points:
        if p["lane"]:
            lane_count[str(p["lane"])] = lane_count.get(str(p["lane"]), 0) + 1
    
    return ResponseModel(
        code=0, message="success",
        data={
            "points": points,
            "type_count": type_count,
            "lane_count": lane_count,
            "total": len(points)
        }
    )
