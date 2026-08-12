"""多级审核流程模型"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class ApprovalRecord(Base):
    """审核主记录"""
    __tablename__ = "approval_records"

    id = Column(Integer, primary_key=True, index=True)
    target_type = Column(String(20), nullable=False, default="shipment")  # 审核对象类型
    target_id = Column(Integer, nullable=False, index=True)               # shipment.id
    target_no = Column(String(50), nullable=False)                        # shipment.shipment_no
    submitter_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    total_cost = Column(Float, default=0)
    current_level = Column(Integer, default=1)                            # 当前审核级别 1/2
    total_levels = Column(Integer, default=2)                             # 总审核级别
    status = Column(String(20), default="pending")                        # pending/level1_ok/approved/rejected
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    submitter = relationship("User", foreign_keys=[submitter_id])
    steps = relationship("ApprovalStep", back_populates="approval", cascade="all, delete-orphan",
                         order_by="ApprovalStep.level")

    def to_dict(self):
        return {
            "id": self.id,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "target_no": self.target_no,
            "submitter_id": self.submitter_id,
            "submitter_name": self.submitter.company_name if self.submitter else "",
            "total_cost": self.total_cost,
            "current_level": self.current_level,
            "total_levels": self.total_levels,
            "status": self.status,
            "steps": [s.to_dict() for s in self.steps] if self.steps else [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ApprovalStep(Base):
    """审核步骤明细"""
    __tablename__ = "approval_steps"

    id = Column(Integer, primary_key=True, index=True)
    approval_id = Column(Integer, ForeignKey("approval_records.id", ondelete="CASCADE"), nullable=False, index=True)
    level = Column(Integer, nullable=False)                              # 1 or 2
    level_label = Column(String(30), default="")                         # "一级审核" / "二级审核"
    approver_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approver_name = Column(String(100), default="")
    action = Column(String(20), default="")                              # "approved" / "rejected"
    comment = Column(String(500), default="")
    acted_at = Column(DateTime, nullable=True)

    approval = relationship("ApprovalRecord", back_populates="steps")
    approver = relationship("User", foreign_keys=[approver_id])

    def to_dict(self):
        return {
            "id": self.id,
            "approval_id": self.approval_id,
            "level": self.level,
            "level_label": self.level_label,
            "approver_id": self.approver_id,
            "approver_name": self.approver_name,
            "action": self.action,
            "comment": self.comment,
            "acted_at": self.acted_at.isoformat() if self.acted_at else None,
        }
