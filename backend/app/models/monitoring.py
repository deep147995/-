"""监控与敏感性分析模型"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from datetime import datetime
import json
from app.database import Base


class CapacitySnapshot(Base):
    __tablename__ = "capacity_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False)
    mode = Column(String(10), nullable=False)
    used_capacity = Column(Float, default=0)
    total_capacity = Column(Float, default=0)
    updated_at = Column(DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "node_id": self.node_id,
            "mode": self.mode,
            "used_capacity": self.used_capacity,
            "total_capacity": self.total_capacity,
            "utilization_pct": round(self.used_capacity / self.total_capacity * 100, 1) if self.total_capacity > 0 else 0,
        }


class SensitivityAnalysis(Base):
    __tablename__ = "sensitivity_analyses"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    param_name = Column(String(50), nullable=False)
    param_values = Column(Text, default="[]")
    optimal_costs = Column(Text, default="[]")
    optimal_times = Column(Text, default="[]")
    route_switches = Column(Text, default="[]")
    created_at = Column(DateTime, default=datetime.now)

    def get_param_values(self):
        try:
            return json.loads(self.param_values)
        except (json.JSONDecodeError, TypeError):
            return []

    def get_optimal_costs(self):
        try:
            return json.loads(self.optimal_costs)
        except (json.JSONDecodeError, TypeError):
            return []

    def get_optimal_times(self):
        try:
            return json.loads(self.optimal_times)
        except (json.JSONDecodeError, TypeError):
            return []

    def get_route_switches(self):
        try:
            return json.loads(self.route_switches)
        except (json.JSONDecodeError, TypeError):
            return []

    def to_dict(self):
        return {
            "id": self.id,
            "order_id": self.order_id,
            "param_name": self.param_name,
            "param_values": self.get_param_values(),
            "optimal_costs": self.get_optimal_costs(),
            "optimal_times": self.get_optimal_times(),
            "route_switches": self.get_route_switches(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
