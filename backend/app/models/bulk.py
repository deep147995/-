"""大宗货物换装优化模型 (Ch3)"""
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey
from datetime import datetime
from app.database import Base


class BulkOrder(Base):
    __tablename__ = "bulk_orders"

    id = Column(Integer, primary_key=True, index=True)
    order_no = Column(String(50), unique=True, nullable=False, index=True)
    cargo_name = Column(String(100), nullable=False)
    cargo_category_id = Column(Integer, ForeignKey("cargo_categories.id"), nullable=True)
    commodity_type = Column(String(30), default="")     # 矿石 / 煤炭 / 粮食
    weight_ton = Column(Float, nullable=False)
    volume_teu = Column(Float, default=0)
    batch_size_ton = Column(Float, default=0)           # 单批次运输量
    value_per_ton = Column(Float, default=0)
    origin_node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False)
    destination_node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False)
    transship_limit = Column(Integer, default=2)        # 最大换装次数
    time_window_h = Column(Float, default=120)
    status = Column(String(20), default="pending")      # pending / optimizing / optimized
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class BulkResult(Base):
    __tablename__ = "bulk_results"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("bulk_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    scheme_rank = Column(Integer, default=1)
    route_sequence = Column(Text, default="[]")         # JSON: 节点ID序列
    mode_sequence = Column(Text, default="[]")          # JSON: 运输方式序列
    total_cost = Column(Float, default=0)
    transport_cost = Column(Float, default=0)
    transship_cost = Column(Float, default=0)
    hub_utilization = Column(Text, default="{}")        # JSON: 换装枢纽使用率
    transship_count = Column(Integer, default=0)        # 换装次数
    total_time_h = Column(Float, default=0)
    total_distance_km = Column(Float, default=0)
    total_carbon_kg = Column(Float, default=0)
    route_segments = Column(Text, default="[]")         # JSON: 分段详情
    convergence_data = Column(Text, default="[]")       # JSON: GA收敛
    ga_params = Column(Text, default="{}")              # JSON: 参数快照
    created_at = Column(DateTime, default=datetime.now)

    def get_route_sequence(self):
        import json
        try: return json.loads(self.route_sequence)
        except: return []

    def get_mode_sequence(self):
        import json
        try: return json.loads(self.mode_sequence)
        except: return []

    def get_convergence_data(self):
        import json
        try: return json.loads(self.convergence_data)
        except: return []

    def get_route_segments(self):
        import json
        try: return json.loads(self.route_segments)
        except: return []

    def get_hub_utilization(self):
        import json
        try: return json.loads(self.hub_utilization)
        except: return {}
