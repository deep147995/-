"""认证相关 Pydantic 模型"""
from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime


class UserRegister(BaseModel):
    email: str
    username: str
    password: str
    confirm_password: str
    role: str = "shipper"  # admin / shipper / carrier / receiver
    company_name: str = ""
    phone: str = ""
    credit_code: Optional[str] = None

    @field_validator("username")
    @classmethod
    def username_min_length(cls, v: str) -> str:
        if len(v.strip()) < 3:
            raise ValueError("用户名至少3个字符")
        return v.strip()

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("密码至少6个字符")
        return v

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        if "password" in info.data and v != info.data["password"]:
            raise ValueError("两次密码输入不一致")
        return v

    @field_validator("role")
    @classmethod
    def role_valid(cls, v: str) -> str:
        if v not in ("admin", "shipper", "carrier", "receiver"):
            raise ValueError("角色必须是 admin/shipper/carrier/receiver 之一")
        return v


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    company_name: str = ""
    phone: str = ""
    credit_code: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
