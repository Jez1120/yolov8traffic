"""
本地视频上传API
用于在没有手机推流时，上传本地视频文件测试AI视觉功能
上传的视频文件会被OpenCV当作视频流读取，和RTSP拉流完全一致
"""
import os
import uuid
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from loguru import logger

from app.core.auth_utils import get_current_user
from app.models import SystemUser
from app.schemas import ResponseModel
from app.services.video_service import stream_manager
from app.core.database import SessionLocal
from app.models.models import EdgeDevice

router = APIRouter()

# 上传目录
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# 允许的视频格式
ALLOWED_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".flv", ".wmv"}


@router.post("/upload/{device_id}", response_model=ResponseModel)
async def upload_video(
    device_id: str,
    file: UploadFile = File(...),
    current_user: SystemUser = Depends(get_current_user)
):
    """上传本地视频文件，替代RTSP拉流进行AI测试
    
    上传后自动启动该设备的视频流处理，使用本地文件作为视频源
    视频会循环播放，直到手动停止
    """
    # 校验文件格式
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的视频格式: {ext}，支持: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # 生成唯一文件名
    file_id = uuid.uuid4().hex[:8]
    save_name = f"{device_id}_{file_id}{ext}"
    save_path = UPLOAD_DIR / save_name
    
    # 保存文件
    try:
        content = await file.read()
        with open(save_path, "wb") as f:
            f.write(content)
        file_size_mb = round(len(content) / 1024 / 1024, 1)
        logger.info(f"视频上传: {save_name} ({file_size_mb}MB), 设备: {device_id}")
    except Exception as e:
        # 清理可能的部分文件
        if save_path.exists():
            save_path.unlink()
        raise HTTPException(status_code=500, detail=f"保存视频失败: {e}")
    
    # 停止该设备已有的流
    stream_manager.stop_stream(device_id)
    
    # 用本地文件路径作为stream_url启动视频流
    # OpenCV的VideoCapture可以直接读取本地视频文件
    local_path = str(save_path.resolve())
    
    # 查询设备类型
    db = SessionLocal()
    try:
        device = db.query(EdgeDevice).filter(EdgeDevice.device_id == device_id).first()
        device_type = device.device_type if device else None
        if device:
            device.status = "online"
            db.commit()
    finally:
        db.close()
    
    stream_manager.start_stream(
        device_id=device_id,
        stream_url=local_path,
        target_fps=10,
        device_type=device_type
    )
    
    return ResponseModel(
        code=0,
        message=f"视频已上传并启动处理",
        data={
            "device_id": device_id,
            "file_name": save_name,
            "file_size_mb": file_size_mb,
            "stream_url": local_path,
            "ws_url": f"/ws/video/{device_id}",
            "ws_detection_url": f"/ws/detection/{device_id}"
        }
    )


@router.get("/files", response_model=ResponseModel)
async def list_uploaded_videos():
    """列出已上传的视频文件"""
    files = []
    for f in UPLOAD_DIR.iterdir():
        if f.is_file() and f.suffix.lower() in ALLOWED_EXTENSIONS:
            files.append({
                "file_name": f.name,
                "file_size_mb": round(f.stat().st_size / 1024 / 1024, 1),
            })
    return ResponseModel(data=files)


@router.delete("/files/{file_name}", response_model=ResponseModel)
async def delete_uploaded_video(
    file_name: str,
    current_user: SystemUser = Depends(get_current_user)
):
    """删除已上传的视频文件"""
    file_path = UPLOAD_DIR / file_name
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")
    
    # 安全检查：确保文件在uploads目录内
    if not str(file_path.resolve()).startswith(str(UPLOAD_DIR.resolve())):
        raise HTTPException(status_code=400, detail="非法路径")
    
    file_path.unlink()
    return ResponseModel(message="文件已删除")
