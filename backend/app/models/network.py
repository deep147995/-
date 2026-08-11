"""网络模型：节点与弧段"""
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Node(Base):
    __tablename__ = "nodes"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(10), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    city = Column(String(50), nullable=False)
    node_type = Column(String(20), nullable=False, default="transshipment")  # origin/transshipment/destination
    facility_type = Column(String(30), default="warehouse")  # port/rail_yard/warehouse/smelter/factory
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)

    # 各方式吞吐上限 (TEU/天)
    capacity_rail = Column(Float, default=0)
    capacity_water = Column(Float, default=0)
    capacity_road = Column(Float, default=0)

    # 换装标准时间 (h)
    transship_time_rw = Column(Float, default=0)  # 铁↔水
    transship_time_rr = Column(Float, default=0)  # 公↔铁
    transship_time_ww = Column(Float, default=0)  # 公↔水

    # 换装费用 (元/TEU)
    transship_cost_rw = Column(Float, default=0)
    transship_cost_rr = Column(Float, default=0)
    transship_cost_ww = Column(Float, default=0)

    current_queue_h = Column(Float, default=0)
    status = Column(String(20), default="normal")  # normal/busy/congested
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    arcs_from = relationship("Arc", foreign_keys="Arc.from_node_id", back_populates="from_node")
    arcs_to = relationship("Arc", foreign_keys="Arc.to_node_id", back_populates="to_node")

    def __repr__(self):
        return f"<Node {self.code} {self.name}>"

    def to_dict(self):
        return {
            "id": self.id, "code": self.code, "name": self.name,
            "city": self.city, "node_type": self.node_type,
            "facility_type": self.facility_type,
            "lat": self.lat, "lng": self.lng,
            "capacity_rail": self.capacity_rail,
            "capacity_water": self.capacity_water,
            "capacity_road": self.capacity_road,
            "current_queue_h": self.current_queue_h,
            "status": self.status,
        }


class Arc(Base):
    __tablename__ = "arcs"
    __table_args__ = (
        UniqueConstraint("from_node_id", "to_node_id", "transport_mode", name="uq_arc_mode"),
    )

    id = Column(Integer, primary_key=True, index=True)
    from_node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False, index=True)
    to_node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False, index=True)
    transport_mode = Column(String(10), nullable=False)  # road/rail/waterway
    distance_km = Column(Float, nullable=False)
    transit_time_h = Column(Float, nullable=False)
    cost_per_teu = Column(Float, nullable=False)
    cost_per_ton = Column(Float, nullable=False)
    speed_kmh = Column(Float, nullable=False)
    carbon_factor = Column(Float, default=0.062)
    is_active = Column(Boolean, default=True)

    from_node = relationship("Node", foreign_keys=[from_node_id], back_populates="arcs_from")
    to_node = relationship("Node", foreign_keys=[to_node_id], back_populates="arcs_to")

    def to_dict(self):
        return {
            "id": self.id,
            "from_node_id": self.from_node_id,
            "to_node_id": self.to_node_id,
            "transport_mode": self.transport_mode,
            "distance_km": self.distance_km,
            "transit_time_h": self.transit_time_h,
            "cost_per_teu": self.cost_per_teu,
            "cost_per_ton": self.cost_per_ton,
            "speed_kmh": self.speed_kmh,
            "carbon_factor": self.carbon_factor,
        }
