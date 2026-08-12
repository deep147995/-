"""用户认证路由: 注册、登录、获取当前用户（多角色支持）"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.auth import UserRegister, UserLogin, UserResponse, TokenResponse
from app.utils.auth import (
    create_access_token,
    get_password_hash,
    verify_password,
    get_current_user,
)

router = APIRouter()


@router.post("/auth/register", response_model=dict, summary="用户注册")
def register(body: UserRegister, db: Session = Depends(get_db)):
    """注册新用户（需选择角色：shipper/carrier/receiver）"""
    if db.query(User).filter(User.username == body.username).first():
        raise HTTPException(status_code=400, detail="用户名已被注册")
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(status_code=400, detail="邮箱已被注册")

    user = User(
        username=body.username,
        email=body.email,
        hashed_password=get_password_hash(body.password),
        role=body.role,
        company_name=body.company_name,
        phone=body.phone,
        credit_code=body.credit_code,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message": "注册成功", "user_id": user.id, "role": user.role}


@router.post("/auth/login", response_model=TokenResponse, summary="用户登录")
def login(body: UserLogin, db: Session = Depends(get_db)):
    """用户登录，返回 JWT token（含角色信息）"""
    user = db.query(User).filter(User.username == body.username).first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    access_token = create_access_token(data={"sub": user.username, "role": user.role})
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.get("/auth/me", response_model=UserResponse, summary="获取当前用户")
def get_me(current_user: User = Depends(get_current_user)):
    """获取当前登录用户信息（需要 Bearer token）"""
    return UserResponse.model_validate(current_user)
