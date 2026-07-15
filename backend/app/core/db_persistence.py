"""
检测结果持久化服务
将AI推理结果写入数据库
注意：此模块在独立线程中运行，需要自行管理数据库会话
使用线程局部存储复用会话，减少频繁创建/销毁的开销

优化: 使用异步写入队列，AI推理线程不再被DB I/O阻塞
"""
import threading
from queue import Queue
from datetime import datetime
from loguru import logger

from app.core.database import SessionLocal
from app.models import (
    PlateRecord, WhitelistVehicle, ParkingEvent,
    AnomalyEvent, Alert, CongestionStat, EdgeDevice
)

_thread_local = threading.local()
_MAX_SESSION_USES = 500

_async_queue: Queue = Queue(maxsize=2000)
_async_writer_started = False
_async_writer_lock = threading.Lock()

_whitelist_cache: dict = {}
_whitelist_cache_lock = threading.Lock()
_whitelist_cache_ttl = 60
_whitelist_cache_timestamp: float = 0


def _get_session():
    if not hasattr(_thread_local, 'session') or _thread_local.session is None:
        _thread_local.session = SessionLocal()
        _thread_local.use_count = 0
    _thread_local.use_count += 1
    if _thread_local.use_count > _MAX_SESSION_USES:
        try:
            _thread_local.session.close()
        except Exception:
            pass
        _thread_local.session = SessionLocal()
        _thread_local.use_count = 1
    return _thread_local.session


def _safe_commit(db):
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise e


def _start_async_writer():
    global _async_writer_started
    with _async_writer_lock:
        if _async_writer_started:
            return
        _async_writer_started = True
        t = threading.Thread(target=_async_writer_loop, daemon=True)
        t.start()
        logger.info("异步DB写入线程已启动")


def _async_writer_loop():
    while True:
        try:
            items = []
            try:
                item = _async_queue.get(timeout=0.5)
                items.append(item)
                while len(items) < 50:
                    try:
                        items.append(_async_queue.get_nowait())
                    except Exception:
                        break
            except Exception:
                pass
            if not items:
                continue
            db = _get_session()
            try:
                for func, args, kwargs in items:
                    try:
                        func(db, *args, **kwargs)
                    except Exception as e:
                        logger.error(f"异步写入失败: {e}")
                _safe_commit(db)
            except Exception as e:
                db.rollback()
                logger.error(f"异步批量提交失败: {e}")
        except Exception as e:
            logger.error(f"异步写入循环异常: {e}")


def _enqueue(func, *args, **kwargs):
    if not _async_writer_started:
        _start_async_writer()
    try:
        _async_queue.put_nowait((func, args, kwargs))
    except Exception:
        logger.warning("异步写入队列已满，丢弃任务")


def _do_sync_device_status(db, device_id, status, error_message=None):
    device = db.query(EdgeDevice).filter(
        EdgeDevice.device_id == device_id
    ).first()
    if device:
        device.status = status
        if status == "online":
            device.last_heartbeat = datetime.now()


def sync_device_status(device_id: str, status: str, error_message: str = None):
    _enqueue(_do_sync_device_status, device_id, status, error_message)


def _do_update_device_heartbeat(db, device_id):
    device = db.query(EdgeDevice).filter(
        EdgeDevice.device_id == device_id
    ).first()
    if device:
        device.last_heartbeat = datetime.now()
        if device.status != "online":
            device.status = "online"


def update_device_heartbeat(device_id: str):
    _enqueue(_do_update_device_heartbeat, device_id)


def _do_save_plate_record(db, plate_number, confidence, camera_id,
                          bbox_x, bbox_y, bbox_w, bbox_h, is_in_whitelist=False):
    record = PlateRecord(
        plate_number=plate_number,
        confidence=confidence,
        camera_id=camera_id,
        detect_time=datetime.now(),
        bbox_x=bbox_x,
        bbox_y=bbox_y,
        bbox_w=bbox_w,
        bbox_h=bbox_h,
        is_in_whitelist=is_in_whitelist
    )
    db.add(record)


def save_plate_record(plate_number: str, confidence: float, camera_id: str,
                      bbox_x: int, bbox_y: int, bbox_w: int, bbox_h: int,
                      is_in_whitelist: bool = False):
    _enqueue(_do_save_plate_record, plate_number, confidence, camera_id,
             bbox_x, bbox_y, bbox_w, bbox_h, is_in_whitelist)


def _do_save_parking_event(db, track_id, camera_id, duration_seconds,
                           threshold_seconds, is_violation,
                           position_x=None, position_y=None,
                           plate_number=None, zone_id=None):
    event = ParkingEvent(
        track_id=track_id,
        plate_number=plate_number,
        camera_id=camera_id,
        zone_id=zone_id,
        enter_time=datetime.now(),
        duration_seconds=duration_seconds,
        threshold_seconds=threshold_seconds,
        is_violation=is_violation,
        position_x=position_x,
        position_y=position_y
    )
    db.add(event)


def save_parking_event(track_id: str, camera_id: str, duration_seconds: int,
                       threshold_seconds: int, is_violation: bool,
                       position_x: int = None, position_y: int = None,
                       plate_number: str = None, zone_id: str = None):
    _enqueue(_do_save_parking_event, track_id, camera_id, duration_seconds,
             threshold_seconds, is_violation, position_x, position_y,
             plate_number, zone_id)


def _do_save_anomaly_event(db, anomaly_type, camera_id, confidence,
                           anomaly_type_label=None,
                           bbox_x=None, bbox_y=None,
                           bbox_w=None, bbox_h=None,
                           position_x=None, position_y=None,
                           affected_lane=None, affected_lane_desc=None):
    event = AnomalyEvent(
        anomaly_type=anomaly_type,
        anomaly_type_label=anomaly_type_label,
        camera_id=camera_id,
        detect_time=datetime.now(),
        confidence=confidence,
        bbox_x=bbox_x,
        bbox_y=bbox_y,
        bbox_w=bbox_w,
        bbox_h=bbox_h,
        position_x=position_x,
        position_y=position_y,
        affected_lane=affected_lane,
        affected_lane_desc=affected_lane_desc,
        status='active'
    )
    db.add(event)


def save_anomaly_event(anomaly_type: str, camera_id: str, confidence: float,
                       anomaly_type_label: str = None,
                       bbox_x: int = None, bbox_y: int = None,
                       bbox_w: int = None, bbox_h: int = None,
                       position_x: int = None, position_y: int = None,
                       affected_lane: int = None, affected_lane_desc: str = None):
    _enqueue(_do_save_anomaly_event, anomaly_type, camera_id, confidence,
             anomaly_type_label, bbox_x, bbox_y, bbox_w, bbox_h,
             position_x, position_y, affected_lane, affected_lane_desc)


def _do_save_alert(db, alert_type, camera_id, alert_level=1,
                   alert_type_label=None, description=None,
                   plate_number=None, track_id=None,
                   position_x=None, position_y=None,
                   source_type=None, source_id=None):
    alert = Alert(
        alert_type=alert_type,
        alert_type_label=alert_type_label,
        source_type=source_type,
        source_id=source_id,
        camera_id=camera_id,
        plate_number=plate_number,
        track_id=track_id,
        alert_time=datetime.now(),
        alert_level=alert_level,
        position_x=position_x,
        position_y=position_y,
        description=description,
        status='pending'
    )
    db.add(alert)


def save_alert(alert_type: str, camera_id: str, alert_level: int = 1,
               alert_type_label: str = None, description: str = None,
               plate_number: str = None, track_id: str = None,
               position_x: int = None, position_y: int = None,
               source_type: str = None, source_id: int = None):
    _enqueue(_do_save_alert, alert_type, camera_id, alert_level,
             alert_type_label, description, plate_number, track_id,
             position_x, position_y, source_type, source_id)


def _do_save_congestion_stat(db, camera_id, total_vehicles,
                             avg_density, congestion_level):
    stat = CongestionStat(
        camera_id=camera_id,
        total_vehicles=total_vehicles,
        avg_density=avg_density,
        congestion_level=congestion_level,
        stat_time=datetime.now()
    )
    db.add(stat)


def save_congestion_stat(camera_id: str, total_vehicles: int,
                         avg_density: float, congestion_level: int):
    _enqueue(_do_save_congestion_stat, camera_id, total_vehicles,
             avg_density, congestion_level)


def _refresh_whitelist_cache():
    global _whitelist_cache, _whitelist_cache_timestamp
    import time as _time
    now = _time.time()
    if now - _whitelist_cache_timestamp < _whitelist_cache_ttl:
        return
    with _whitelist_cache_lock:
        if now - _whitelist_cache_timestamp < _whitelist_cache_ttl:
            return
        try:
            db = SessionLocal()
            try:
                now_dt = datetime.now()
                vehicles = db.query(WhitelistVehicle).filter(
                    WhitelistVehicle.status == 1,
                    WhitelistVehicle.valid_from <= now_dt,
                    WhitelistVehicle.valid_to >= now_dt
                ).all()
                _whitelist_cache = {v.plate_number: True for v in vehicles}
                _whitelist_cache_timestamp = now
            finally:
                db.close()
        except Exception as e:
            logger.error(f"刷新白名单缓存失败: {e}")


def check_whitelist(plate_number: str) -> bool:
    _refresh_whitelist_cache()
    with _whitelist_cache_lock:
        return plate_number in _whitelist_cache
