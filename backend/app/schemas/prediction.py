"""需求预测相关 Pydantic 模型"""
from pydantic import BaseModel, Field
from typing import Optional


class PredictionResult(BaseModel):
    """单条预测结果"""
    period: str
    route_name: str = ""
    cargo_type: str = ""
    predicted_volume: float = 0
    predicted_orders: int = 0
    confidence: float = 0.5
    historical_avg: float = 0
    trend_factor: float = 1.0


class TrendPoint(BaseModel):
    """趋势数据点"""
    period: str
    inquiry_count: int = 0
    shipment_count: int = 0
    total_weight: float = 0
    total_cost: float = 0
    is_predicted: bool = False  # True=预测值, False=历史值
