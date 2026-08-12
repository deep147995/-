"""预置路径模板模型"""
from sqlalchemy import Column, Integer, String, Float, Text
from app.database import Base
import json


class RouteTemplate(Base):
    """常用多式联运路径模板"""
    __tablename__ = "route_templates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    origin_node_id = Column(Integer, nullable=False)
    dest_node_id = Column(Integer, nullable=False)
    origin_city = Column(String(50), default="")
    dest_city = Column(String(50), default="")
    cargo_types = Column(Text, default="[]")     # JSON: ["general", "nonferrous", "machinery"]
    path_nodes = Column(Text, default="[]")      # JSON: [1, 3, 7, 10, 12, 16]
    mode_sequence = Column(Text, default="[]")   # JSON: ["rail", "rail", "waterway", ...]
    typical_cost = Column(Float, default=0)      # 参考费用（元/吨）
    typical_time = Column(Float, default=0)      # 参考时间（小时）
    transship_count = Column(Integer, default=0)
    schedule_note = Column(String(500), default="")  # 班期参考
    is_active = Column(Integer, default=1)

    def get_path_nodes(self):
        try:
            return json.loads(self.path_nodes)
        except (json.JSONDecodeError, TypeError):
            return []

    def get_mode_sequence(self):
        try:
            return json.loads(self.mode_sequence)
        except (json.JSONDecodeError, TypeError):
            return []

    def get_cargo_types(self):
        try:
            return json.loads(self.cargo_types)
        except (json.JSONDecodeError, TypeError):
            return []

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "origin_node_id": self.origin_node_id,
            "dest_node_id": self.dest_node_id,
            "origin_city": self.origin_city,
            "dest_city": self.dest_city,
            "cargo_types": self.get_cargo_types(),
            "path_nodes": self.get_path_nodes(),
            "mode_sequence": self.get_mode_sequence(),
            "typical_cost": self.typical_cost,
            "typical_time": self.typical_time,
            "transship_count": self.transship_count,
            "schedule_note": self.schedule_note,
        }
