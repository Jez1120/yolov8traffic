"""
WebSocket视频传输API
实时推送视频帧和AI识别结果到前端
架构: 手机RTMP推流 → ZLMediaKit → 后端RTSP拉流+AI推理 → WebSocket → 前端展示
"""
import json
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from loguru import logger

from app.core.config import settings
from app.core.auth_utils import decode_access_token
from app.core import db_persistence
from app.services.video_service import stream_manager

router = APIRouter()


async def verify_ws_token(token: str = None) -> bool:
    """验证WebSocket连接的token"""
    if not token:
        return False
    payload = decode_access_token(token)
    return payload is not None


@router.websocket("/ws/video/{device_id}")
async def websocket_video(
    websocket: WebSocket,
    device_id: str,
    token: str = Query(None)
):
    """
    WebSocket视频流端点
    前端连接后持续接收视频帧(Base64编码)和AI识别结果
    支持token认证和心跳
    """
    # Token认证
    if not await verify_ws_token(token):
        await websocket.close(code=4001, reason="认证失败")
        return
    
    await websocket.accept()
    logger.info(f"WebSocket视频连接: {device_id}")
    
    db_persistence.update_device_heartbeat(device_id)
    
    last_sent_frame_id = -1
    
    try:
        while True:
            current_frame_id = stream_manager.get_frame_id(device_id)
            frame_base64 = stream_manager.get_frame(device_id)
            
            if frame_base64:
                if current_frame_id == last_sent_frame_id:
                    await asyncio.sleep(0.02)
                    continue
                last_sent_frame_id = current_frame_id
                
                detections = stream_manager.get_detection_results(device_id)
                parking_violations = stream_manager.get_parking_violations(device_id)
                congestion_data = stream_manager.get_congestion_data(device_id)
                anomaly_events = stream_manager.get_anomaly_events(device_id)
                parking_zones = stream_manager.get_parking_zones(device_id)
                
                has_extra = bool(detections or parking_violations or congestion_data or anomaly_events)
                
                if has_extra:
                    msg = json.dumps({
                        "type": "frame_with_detection",
                        "frame": frame_base64,
                        "detections": detections,
                        "parking_violations": parking_violations,
                        "parking_zones": parking_zones,
                        "congestion": congestion_data,
                        "anomalies": anomaly_events
                    })
                    await websocket.send_text(msg)
                else:
                    await websocket.send_text(frame_base64)
                    
                await asyncio.sleep(0.04)
            else:
                status = stream_manager.get_stream_status(device_id)
                if status:
                    msg = json.dumps({
                        "type": "status",
                        "data": status
                    })
                else:
                    msg = json.dumps({
                        "type": "status",
                        "data": {"status": "not_started", "device_id": device_id}
                    })
                await websocket.send_text(msg)
                await asyncio.sleep(0.5)
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket视频断开: {device_id}")
    except Exception as e:
        logger.error(f"WebSocket视频异常: {e}")
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


@router.websocket("/ws/video/all")
async def websocket_video_all(
    websocket: WebSocket,
    token: str = Query(None)
):
    """
    WebSocket多路视频流端点
    推送所有活跃设备的视频帧和识别结果(JSON格式)
    """
    if not await verify_ws_token(token):
        await websocket.close(code=4001, reason="认证失败")
        return
    
    await websocket.accept()
    logger.info("WebSocket视频连接: 所有视频流")
    
    try:
        while True:
            active_streams = stream_manager.get_all_active_streams()
            frames = {}
            for device_id in active_streams:
                frame = stream_manager.get_frame(device_id)
                if frame:
                    frames[device_id] = {"frame": frame}
            if frames:
                msg = json.dumps({"type": "frames", "data": frames})
                await websocket.send_text(msg)
            else:
                all_status = stream_manager.get_all_stream_status()
                msg = json.dumps({"type": "status", "data": all_status})
                await websocket.send_text(msg)
            await asyncio.sleep(0.1)
            
    except WebSocketDisconnect:
        logger.info("WebSocket视频断开: 所有视频流")
    except Exception as e:
        logger.error(f"WebSocket视频异常: {e}")
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


@router.websocket("/ws/detection/{device_id}")
async def websocket_detection(
    websocket: WebSocket,
    device_id: str,
    token: str = Query(None)
):
    """
    WebSocket检测数据端点（FLV模式专用）
    FLV模式下前端直接从ZLMediaKit拉HTTP-FLV流看视频，
    此端点只推送AI识别结果（不推送视频帧），大幅降低延迟
    支持前端发送ping心跳，后端回复pong
    """
    if not await verify_ws_token(token):
        await websocket.close(code=4001, reason="认证失败")
        return
    
    await websocket.accept()
    logger.info(f"WebSocket检测数据连接: {device_id}")
    
    # 连接时更新心跳
    db_persistence.update_device_heartbeat(device_id)
    
    # 心跳检测任务
    last_heartbeat_time = asyncio.get_event_loop().time()
    heartbeat_timeout = settings.WS_HEARTBEAT_INTERVAL * 3
    
    async def receive_heartbeat():
        """接收前端心跳消息"""
        nonlocal last_heartbeat_time
        try:
            while True:
                data = await websocket.receive_text()
                try:
                    msg = json.loads(data)
                    if msg.get("type") == "ping":
                        last_heartbeat_time = asyncio.get_event_loop().time()
                        await websocket.send_text(json.dumps({"type": "pong"}))
                        db_persistence.update_device_heartbeat(device_id)
                except json.JSONDecodeError:
                    pass
        except Exception:
            pass
    
    # 启动心跳接收任务
    heartbeat_task = asyncio.create_task(receive_heartbeat())

    last_detection_hash = None

    try:
        while True:
            if asyncio.get_event_loop().time() - last_heartbeat_time > heartbeat_timeout:
                logger.warning(f"WebSocket心跳超时: {device_id}")
                break

            detections = stream_manager.get_detection_results(device_id)
            parking_violations = stream_manager.get_parking_violations(device_id)
            congestion_data = stream_manager.get_congestion_data(device_id)
            anomaly_events = stream_manager.get_anomaly_events(device_id)
            parking_zones = stream_manager.get_parking_zones(device_id)

            has_data = bool(detections or parking_violations or congestion_data or anomaly_events)

            if has_data:
                current_hash = (len(detections), len(parking_violations), 
                               len(anomaly_events), 
                               congestion_data is not None)
                if current_hash == last_detection_hash:
                    await asyncio.sleep(0.1)
                    continue
                last_detection_hash = current_hash

                msg = json.dumps({
                    "type": "detection",
                    "detections": detections,
                    "parking_violations": parking_violations,
                    "parking_zones": parking_zones,
                    "congestion": congestion_data,
                    "anomalies": anomaly_events
                })
                await websocket.send_text(msg)
                await asyncio.sleep(0.1)
            else:
                if last_detection_hash is not None:
                    msg = json.dumps({
                        "type": "detection",
                        "detections": [],
                        "parking_violations": [],
                        "congestion": None,
                        "anomalies": []
                    })
                    await websocket.send_text(msg)
                    last_detection_hash = None
                await asyncio.sleep(0.5)

    except WebSocketDisconnect:
        logger.info(f"WebSocket检测数据断开: {device_id}")
    except Exception as e:
        logger.error(f"WebSocket检测数据异常: {e}")
    finally:
        heartbeat_task.cancel()
        try:
            await websocket.close()
        except Exception:
            pass


@router.websocket("/ws/status")
async def websocket_status(
    websocket: WebSocket,
    token: str = Query(None)
):
    """
    WebSocket状态端点
    推送所有视频流的状态信息
    """
    if not await verify_ws_token(token):
        await websocket.close(code=4001, reason="认证失败")
        return
    
    await websocket.accept()
    logger.info("WebSocket状态连接")
    
    try:
        while True:
            all_status = stream_manager.get_all_stream_status()
            msg = json.dumps({
                "type": "stream_status",
                "data": all_status
            })
            await websocket.send_text(msg)
            await asyncio.sleep(2)
            
    except WebSocketDisconnect:
        logger.info("WebSocket状态断开")
    except Exception as e:
        logger.error(f"WebSocket状态异常: {e}")
    finally:
        try:
            await websocket.close()
        except Exception:
            pass
