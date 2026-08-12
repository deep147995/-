"""角色权限控制依赖"""
from fastapi import Depends, HTTPException, status
from app.models.user import User
from app.utils.auth import get_current_user


def require_role(*allowed_roles: str):
    """FastAPI 依赖工厂：检查当前用户是否拥有指定角色"""
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"该操作需要 {'/'.join(allowed_roles)} 权限",
            )
        return current_user
    return role_checker


# 常用角色检查器
require_shipper = require_role("shipper", "admin")
require_carrier = require_role("carrier", "admin")
require_admin = require_role("admin")
