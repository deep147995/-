"""询价、报价、运输订单与追踪模型"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
import json
from app.database import Base


class Inquiry(Base):
    """询价单 — 托运人发布"""
    __tablename__ = "inquiries"

    id = Column(Integer, primary_key=True, index=True)
    inquiry_no = Column(String(50), unique=True, nullable=False, index=True)
    shipper_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    cargo_name = Column(String(100), nullable=False)
    cargo_type = Column(String(30), nullable=False, default="general")  # general/nonferrous/machinery
    weight_ton = Column(Float, nullable=False)
    origin_city = Column(String(50), nullable=False)    # 城市名（模糊匹配用）
    dest_city = Column(String(50), nullable=False)
    origin_node_id = Column(Integer, ForeignKey("nodes.id"), nullable=True)
    dest_node_id = Column(Integer, ForeignKey("nodes.id"), nullable=True)
    desired_price = Column(Float, nullable=True)       # 期望价格（元/吨）
    desired_time_h = Column(Float, nullable=True)      # 期望时效（小时）
    route_ref = Column(Text, default="{}")              # 参考路径 JSON
    status = Column(String(20), default="open")         # open / bidding / accepted / closed
    created_at = Column(DateTime, default=datetime.now)

    shipper = relationship("User", foreign_keys=[shipper_id])
    quotations = relationship("Quotation", back_populates="inquiry", cascade="all, delete-orphan")

    def get_route_ref(self):
        try:
            return json.loads(self.route_ref)
        except (json.JSONDecodeError, TypeError):
            return {}

    def to_dict(self):
        return {
            "id": self.id,
            "inquiry_no": self.inquiry_no,
            "shipper_id": self.shipper_id,
            "shipper_name": self.shipper.company_name if self.shipper else None,
            "cargo_name": self.cargo_name,
            "cargo_type": self.cargo_type,
            "weight_ton": self.weight_ton,
            "origin_city": self.origin_city,
            "dest_city": self.dest_city,
            "origin_node_id": self.origin_node_id,
            "dest_node_id": self.dest_node_id,
            "desired_price": self.desired_price,
            "desired_time_h": self.desired_time_h,
            "route_ref": self.get_route_ref(),
            "status": self.status,
            "quotation_count": len(self.quotations) if self.quotations else 0,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Quotation(Base):
    """报价单 — 承运人报价"""
    __tablename__ = "quotations"

    id = Column(Integer, primary_key=True, index=True)
    inquiry_id = Column(Integer, ForeignKey("inquiries.id", ondelete="CASCADE"), nullable=False, index=True)
    carrier_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    price_per_ton = Column(Float, nullable=False)       # 报价（元/吨）
    total_price = Column(Float, nullable=False)          # 总价
    available_days = Column(Integer, default=3)          # 可执行天数
    valid_until = Column(DateTime, nullable=True)        # 报价有效期
    note = Column(String(500), default="")               # 备注
    status = Column(String(20), default="pending")       # pending / accepted / rejected
    created_at = Column(DateTime, default=datetime.now)

    inquiry = relationship("Inquiry", back_populates="quotations")
    carrier = relationship("User", foreign_keys=[carrier_id])

    def to_dict(self):
        return {
            "id": self.id,
            "inquiry_id": self.inquiry_id,
            "carrier_id": self.carrier_id,
            "carrier_name": self.carrier.company_name if self.carrier else None,
            "price_per_ton": self.price_per_ton,
            "total_price": self.total_price,
            "available_days": self.available_days,
            "valid_until": self.valid_until.isoformat() if self.valid_until else None,
            "note": self.note,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Shipment(Base):
    """运输订单"""
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    shipment_no = Column(String(50), unique=True, nullable=False, index=True)
    inquiry_id = Column(Integer, ForeignKey("inquiries.id"), nullable=True)
    quotation_id = Column(Integer, ForeignKey("quotations.id"), nullable=True)
    shipper_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    carrier_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    route_info = Column(Text, default="{}")       # JSON: 路径信息
    cargo_info = Column(Text, default="{}")       # JSON: 货物信息
    total_cost = Column(Float, default=0)
    status = Column(String(20), default="pending")  # pending/pending_review/review_rejected/in_transit/delivered/completed/cancelled
    need_approval = Column(Boolean, default=False)   # 是否需要多级审核（大额订单）
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    shipper = relationship("User", foreign_keys=[shipper_id])
    carrier = relationship("User", foreign_keys=[carrier_id])
    events = relationship("ShipmentEvent", back_populates="shipment", cascade="all, delete-orphan",
                          order_by="ShipmentEvent.timestamp")

    def get_route_info(self):
        try:
            return json.loads(self.route_info)
        except (json.JSONDecodeError, TypeError):
            return {}

    def get_cargo_info(self):
        try:
            return json.loads(self.cargo_info)
        except (json.JSONDecodeError, TypeError):
            return {}

    def to_dict(self):
        return {
            "id": self.id,
            "shipment_no": self.shipment_no,
            "inquiry_id": self.inquiry_id,
            "quotation_id": self.quotation_id,
            "shipper_id": self.shipper_id,
            "shipper_name": self.shipper.company_name if self.shipper else None,
            "carrier_id": self.carrier_id,
            "carrier_name": self.carrier.company_name if self.carrier else None,
            "route_info": self.get_route_info(),
            "cargo_info": self.get_cargo_info(),
            "total_cost": self.total_cost,
            "status": self.status,
            "need_approval": self.need_approval,
            "events": [e.to_dict() for e in self.events] if self.events else [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ShipmentEvent(Base):
    """运输追踪事件"""
    __tablename__ = "shipment_events"

    id = Column(Integer, primary_key=True, index=True)
    shipment_id = Column(Integer, ForeignKey("shipments.id", ondelete="CASCADE"), nullable=False, index=True)
    node_name = Column(String(100), default="")         # 节点名称
    event_type = Column(String(30), default="departed")  # departed/arrived/transshipping/loaded/unloaded
    location = Column(String(200), default="")           # 具体位置
    timestamp = Column(DateTime, default=datetime.now)
    note = Column(String(500), default="")

    shipment = relationship("Shipment", back_populates="events")

    def to_dict(self):
        return {
            "id": self.id,
            "shipment_id": self.shipment_id,
            "node_name": self.node_name,
            "event_type": self.event_type,
            "location": self.location,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "note": self.note,
            "label": _event_label(self.event_type),
        }


def _event_label(et: str) -> str:
    _map = {
        "departed": "已发出", "arrived": "已到达",
        "transshipping": "换装中", "loaded": "已装车/船",
        "unloaded": "已卸货", "exception": "异常/延误",
    }
    return _map.get(et, et)
