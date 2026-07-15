"""
AI模型管理API
提供模型列表查询、激活、停用、状态查询等接口
"""
from fastapi import APIRouter, Depends, HTTPException

from app.core.auth_utils import get_current_user
from app.models import SystemUser
from app.schemas import ResponseModel
from app.services.model_service import model_manager

router = APIRouter()


@router.get("/list")
async def get_models():
    """获取所有模型列表（含激活状态）"""
    models = model_manager.get_all_models_info()
    return ResponseModel(
        code=0,
        message="success",
        data=models
    )


@router.get("/status")
async def get_models_status():
    """获取所有模型状态摘要"""
    status = model_manager.get_status()
    return ResponseModel(
        code=0,
        message="success",
        data=status
    )


@router.get("/{model_type}")
async def get_model_detail(model_type: str):
    """获取单个模型详情"""
    if model_type not in model_manager.MODEL_REGISTRY:
        raise HTTPException(status_code=404, detail=f"未知模型类型: {model_type}")

    info = model_manager.model_info.get(model_type, {})
    is_active = model_manager.is_active(model_type)
    model = model_manager.models.get(model_type)

    return ResponseModel(
        code=0,
        message="success",
        data={
            "model_id": info.get("model_id", ""),
            "model_name": info.get("model_name", ""),
            "model_type": info.get("model_type", ""),
            "version": info.get("version", "v1.0"),
            "file_size_mb": info.get("file_size_mb", 0),
            "is_active": is_active,
            "status": info.get("status", "not_found"),
            "description": info.get("description", ""),
            "model_path": info.get("model_path", ""),
            "class_count": len(model.class_names) if model and model.loaded else 0,
            "class_names": dict(model.class_names) if model and model.loaded else {},
            "device": model_manager.model_info.get(model_type, {}).get("device", ""),
        }
    )


@router.post("/{model_type}/activate")
async def activate_model(
    model_type: str,
    current_user: SystemUser = Depends(get_current_user)
):
    """激活模型 - 加载到显存"""
    if model_type not in model_manager.MODEL_REGISTRY:
        raise HTTPException(status_code=404, detail=f"未知模型类型: {model_type}")

    info = model_manager.model_info.get(model_type, {})
    if not info.get("file_exists", False):
        raise HTTPException(status_code=400, detail=f"模型文件不存在，无法激活: {model_type}")

    if model_manager.is_active(model_type):
        return ResponseModel(
            code=0,
            message=f"模型 {info.get('model_name', model_type)} 已处于激活状态",
            data=model_manager.get_all_models_info()
        )

    success = model_manager.activate_model(model_type)
    if success:
        return ResponseModel(
            code=0,
            message=f"模型 {info.get('model_name', model_type)} 激活成功",
            data=model_manager.get_all_models_info()
        )
    else:
        raise HTTPException(status_code=500, detail=f"模型激活失败: {model_type}")


@router.post("/{model_type}/deactivate")
async def deactivate_model(
    model_type: str,
    current_user: SystemUser = Depends(get_current_user)
):
    """停用模型 - 卸载释放显存"""
    if model_type not in model_manager.MODEL_REGISTRY:
        raise HTTPException(status_code=404, detail=f"未知模型类型: {model_type}")

    if not model_manager.is_active(model_type):
        return ResponseModel(
            code=0,
            message=f"模型 {model_type} 未激活，无需停用",
            data=model_manager.get_all_models_info()
        )

    info = model_manager.model_info.get(model_type, {})
    success = model_manager.deactivate_model(model_type)
    if success:
        return ResponseModel(
            code=0,
            message=f"模型 {info.get('model_name', model_type)} 已停用",
            data=model_manager.get_all_models_info()
        )
    else:
        raise HTTPException(status_code=500, detail=f"模型停用失败: {model_type}")


@router.post("/refresh")
async def refresh_models(
    current_user: SystemUser = Depends(get_current_user)
):
    """刷新模型列表（重新扫描模型目录）"""
    # 重置初始化状态，强制重新扫描
    model_manager._initialized = False
    model_manager.initialize()
    return ResponseModel(
        code=0,
        message="模型列表已刷新",
        data=model_manager.get_all_models_info()
    )
