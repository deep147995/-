"""敏感性分析 Schemas"""
from pydantic import BaseModel, Field
from typing import Optional, List


class SensitivityRequest(BaseModel):
    """敏感性分析请求"""
    order_id: int = Field(..., description="订单ID")
    param_name: str = Field(..., description="参数名: value_per_ton/time_window_h/damage_rate_multiplier")
    param_range: List[float] = Field(..., min_length=2, max_length=2, description="参数范围 [min, max]")
    steps: int = Field(10, ge=5, le=50, description="步数")
    ga_params: Optional[dict] = Field(None, description="GA参数")


class SensitivityResultItem(BaseModel):
    param_value: float
    total_cost: float
    total_time_h: float
    total_carbon_kg: float
    mode_sequence: List[str]
    route_nodes: List[int]


class SensitivityResponse(BaseModel):
    order_id: int
    param_name: str
    param_values: List[float]
    optimal_costs: List[float]
    optimal_times: List[float]
    results: List[SensitivityResultItem]
    switch_points: List[dict] = []
