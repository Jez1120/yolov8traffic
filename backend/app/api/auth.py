"""
认证API
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from datetime import datetime

from app.core.database import get_db
from app.core.auth_utils import verify_password, create_access_token, get_current_user
from app.models import SystemUser
from app.schemas import ResponseModel, UserLogin, UserInfo

router = APIRouter()


@router.post("/login")
async def login(
    login_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):
    """用户登录"""
    # 查询用户
    user = db.query(SystemUser).filter(
        SystemUser.username == login_data.username
    ).first()

    if not user:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    # 验证密码（兼容明文和bcrypt哈希两种格式，平滑迁移）
    if user.password_hash.startswith("$2b$") or user.password_hash.startswith("$2a$"):
        # bcrypt哈希格式，使用passlib验证
        if not verify_password(login_data.password, user.password_hash):
            raise HTTPException(status_code=401, detail="用户名或密码错误")
    else:
        # 旧版明文密码，验证后自动升级为bcrypt哈希
        if user.password_hash != login_data.password:
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        # 自动升级：将明文密码转为bcrypt哈希
        from app.core.auth_utils import hash_password
        user.password_hash = hash_password(login_data.password)

    if not user.is_active:
        raise HTTPException(status_code=403, detail="用户已被禁用")

    # 更新登录信息
    user.last_login_time = datetime.now()
    user.last_login_ip = request.client.host if request.client else None
    db.commit()

    # 生成JWT令牌
    token = create_access_token(data={"sub": user.username})

    return ResponseModel(
        code=0,
        message="登录成功",
        data={
            "token": token,
            "user": {
                "id": user.id,
                "username": user.username,
                "real_name": user.real_name,
                "role": user.role
            }
        }
    )


@router.get("/info")
async def get_user_info(
    current_user: SystemUser = Depends(get_current_user)
):
    """获取当前用户信息（从JWT令牌中提取）"""
    return ResponseModel(
        code=0,
        message="success",
        data=UserInfo.model_validate(current_user)
    )


@router.post("/logout")
async def logout(
    current_user: SystemUser = Depends(get_current_user)
):
    """用户登出（JWT无状态，前端清除token即可，此接口用于记录审计）"""
    return ResponseModel(
        code=0,
        message="退出成功"
    )
