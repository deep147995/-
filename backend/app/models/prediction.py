"""需求预测模型"""
from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from app.database import Base


class DemandPrediction(Base):
    """需求预测记录 — 按周期/线路/货物类型存储预测结果"""
    __tablename__ = "demand_predictions"

    id = Column(Integer, primary_key=True, index=True)
    period = Column(String(20), nullable=False, index=True)         # e.g. "2026-09"
    route_name = Column(String(100), default="", index=True)        # e.g. "长沙→上海" or "" for overall
    cargo_type = Column(String(30), default="")                     # e.g. "general" or "" for overall
    predicted_volume = Column(Float, default=0)                     # 预测运量（吨）
    predicted_orders = Column(Integer, default=0)                   # 预测订单数
    confidence = Column(Float, default=0.5)                         # 置信度 0-1
    historical_avg = Column(Float, default=0)                       # 历史平均
    trend_factor = Column(Float, default=1.0)                       # 趋势因子
    created_at = Column(DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "period": self.period,
            "route_name": self.route_name,
            "cargo_type": self.cargo_type,
            "predicted_volume": round(self.predicted_volume, 2),
            "predicted_orders": self.predicted_orders,
            "confidence": round(self.confidence, 3),
            "historical_avg": round(self.historical_avg, 2),
            "trend_factor": round(self.trend_factor, 3),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
