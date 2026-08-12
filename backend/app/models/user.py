"""用户认证模型 — 支持多角色：admin / shipper / carrier / receiver"""
from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
    role = Column(String(20), default="shipper")  # admin / shipper / carrier / receiver
    company_name = Column(String(200), default="")
    phone = Column(String(20), default="")
    credit_code = Column(String(50), nullable=True)  # 统一社会信用代码（选填）
    created_at = Column(DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "role": self.role,
            "company_name": self.company_name,
            "phone": self.phone,
            "credit_code": self.credit_code,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
