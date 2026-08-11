"""订单与优化结果模型"""
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import json
from app.database import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_no = Column(String(50), unique=True, nullable=False, index=True)
    cargo_name = Column(String(100), nullable=False)
    cargo_category_id = Column(Integer, ForeignKey("cargo_categories.id"), nullable=True)
    weight_ton = Column(Float, nullable=False)
    volume_teu = Column(Float, default=0)
    value_per_ton = Column(Float, nullable=False)
    origin_node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False)
    destination_node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False)
    time_window_h = Column(Float, default=72)
    is_urgent = Column(Boolean, default=False)
    status = Column(String(20), default="pending")
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    origin_node = relationship("Node", foreign_keys=[origin_node_id])
    destination_node = relationship("Node", foreign_keys=[destination_node_id])
    cargo_category = relationship("CargoCategory")
    results = relationship("OptimizationResult", back_populates="order", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "order_no": self.order_no,
            "cargo_name": self.cargo_name,
            "cargo_category_id": self.cargo_category_id,
            "cargo_category_name": self.cargo_category.name if self.cargo_category else None,
            "weight_ton": self.weight_ton,
            "volume_teu": self.volume_teu,
            "value_per_ton": self.value_per_ton,
            "origin_node_id": self.origin_node_id,
            "origin_name": self.origin_node.name if self.origin_node else None,
            "destination_node_id": self.destination_node_id,
            "destination_name": self.destination_node.name if self.destination_node else None,
            "time_window_h": self.time_window_h,
            "is_urgent": self.is_urgent,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class OptimizationResult(Base):
    __tablename__ = "optimization_results"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    scheme_rank = Column(Integer, default=1)
    route_sequence = Column(Text, default="[]")   # JSON: 节点ID序列
    mode_sequence = Column(Text, default="[]")    # JSON: 运输方式序列
    total_cost = Column(Float, default=0)
    transport_cost = Column(Float, default=0)
    transship_cost = Column(Float, default=0)
    time_cost = Column(Float, default=0)
    damage_cost = Column(Float, default=0)
    penalty_cost = Column(Float, default=0)
    total_time_h = Column(Float, default=0)
    total_distance_km = Column(Float, default=0)
    total_carbon_kg = Column(Float, default=0)
    convergence_data = Column(Text, default="[]")  # JSON: 收敛曲线
    route_segments = Column(Text, default="[]")     # JSON: 详细分段信息
    is_joint = Column(Boolean, default=False)
    related_order_ids = Column(Text, default="[]")
    ga_params = Column(Text, default="{}")
    created_at = Column(DateTime, default=datetime.now)

    order = relationship("Order", back_populates="results")

    def get_route_sequence(self):
        try:
            return json.loads(self.route_sequence)
        except (json.JSONDecodeError, TypeError):
            return []

    def get_mode_sequence(self):
        try:
            return json.loads(self.mode_sequence)
        except (json.JSONDecodeError, TypeError):
            return []

    def get_convergence_data(self):
        try:
            return json.loads(self.convergence_data)
        except (json.JSONDecodeError, TypeError):
            return []

    def get_route_segments(self):
        try:
            return json.loads(self.route_segments)
        except (json.JSONDecodeError, TypeError):
            return []

    def to_dict(self):
        return {
            "id": self.id,
            "order_id": self.order_id,
            "scheme_rank": self.scheme_rank,
            "route_sequence": self.get_route_sequence(),
            "mode_sequence": self.get_mode_sequence(),
            "total_cost": round(self.total_cost, 2),
            "transport_cost": round(self.transport_cost, 2),
            "transship_cost": round(self.transship_cost, 2),
            "time_cost": round(self.time_cost, 2),
            "damage_cost": round(self.damage_cost, 2),
            "penalty_cost": round(self.penalty_cost, 2),
            "total_time_h": round(self.total_time_h, 2),
            "total_distance_km": round(self.total_distance_km, 2),
            "total_carbon_kg": round(self.total_carbon_kg, 2),
            "convergence_data": self.get_convergence_data(),
            "route_segments": self.get_route_segments(),
            "is_joint": self.is_joint,
            "related_order_ids": json.loads(self.related_order_ids) if self.related_order_ids else [],
            "ga_params": json.loads(self.ga_params) if self.ga_params else {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
