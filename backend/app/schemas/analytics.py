"""客户数据分析相关 Pydantic 模型"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date


class DateFilter(BaseModel):
    """日期范围筛选"""
    start_date: Optional[str] = Field(None, description="开始日期 yyyy-mm-dd")
    end_date: Optional[str] = Field(None, description="结束日期 yyyy-mm-dd")


class OverviewMetrics(BaseModel):
    """客户汇总指标"""
    total_orders: int = 0
    total_cost: float = 0
    total_weight_ton: float = 0
    avg_cost_per_ton: float = 0
    avg_delivery_days: float = 0
    completed_orders: int = 0
    in_transit_orders: int = 0
    completion_rate: float = 0
    top_carrier: dict = {}
    top_route: dict = {}
    cost_trend: str = "stable"


class CarrierPerformance(BaseModel):
    """承运人表现"""
    carrier_id: int
    carrier_name: str
    total_orders: int = 0
    total_cost: float = 0
    total_weight: float = 0
    avg_price_per_ton: float = 0
    avg_delivery_days: float = 0
    on_time_rate: float = 0
    completed_orders: int = 0
    routes: List[str] = []


class RouteAnalysis(BaseModel):
    """线路效率分析"""
    route_name: str
    origin: str
    dest: str
    order_count: int = 0
    total_cost: float = 0
    total_weight: float = 0
    avg_cost_per_ton: float = 0
    avg_distance_km: float = 0
    avg_time_h: float = 0
    carrier_count: int = 0
    carriers: List[str] = []


class TrendPoint(BaseModel):
    """月度趋势数据点"""
    period: str
    order_count: int = 0
    total_weight: float = 0
    total_cost: float = 0
    avg_delivery_days: float = 0
    avg_cost_per_ton: float = 0


class OptimizationSuggestion(BaseModel):
    """优化建议"""
    type: str = "general"  # cost/time/carrier/route/seasonal
    title: str = ""
    detail: str = ""
    severity: str = "info"  # info/warning/danger
    action: str = ""        # 建议操作
