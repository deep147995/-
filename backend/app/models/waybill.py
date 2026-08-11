"""电子运单模型"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import json
from app.database import Base


class Waybill(Base):
    __tablename__ = "waybills"

    id = Column(Integer, primary_key=True, index=True)
    waybill_no = Column(String(50), unique=True, nullable=False, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    result_id = Column(Integer, ForeignKey("optimization_results.id"), nullable=True)
    shipper = Column(String(100), default="")
    consignee = Column(String(100), default="")
    mto = Column(String(100), default="湘通智链多式联运平台")
    container_type = Column(String(20), default="40尺标准柜")
    route_json = Column(Text, default="[]")
    hash_signature = Column(String(64), default="")
    status = Column(String(20), default="draft")  # draft/issued/in_transit/completed
    issued_at = Column(DateTime, default=datetime.now)
    created_at = Column(DateTime, default=datetime.now)

    order = relationship("Order")
    result = relationship("OptimizationResult")

    def get_route(self):
        try:
            return json.loads(self.route_json)
        except (json.JSONDecodeError, TypeError):
            return []

    def to_dict(self):
        return {
            "id": self.id,
            "waybill_no": self.waybill_no,
            "order_id": self.order_id,
            "result_id": self.result_id,
            "shipper": self.shipper,
            "consignee": self.consignee,
            "mto": self.mto,
            "container_type": self.container_type,
            "route_json": self.get_route(),
            "hash_signature": self.hash_signature,
            "status": self.status,
            "issued_at": self.issued_at.isoformat() if self.issued_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
