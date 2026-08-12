"""大宗换装优化 Pydantic 请求/响应模型"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class BulkOrderCreate(BaseModel):
    cargo_name: str
    cargo_category_id: Optional[int] = None
    commodity_type: str = ""          # 矿石/煤炭/粮食
    weight_ton: float
    volume_teu: float = 0
    batch_size_ton: float = 0
    value_per_ton: float = 0
    origin_node_id: int
    destination_node_id: int
    transship_limit: int = 2
    time_window_h: float = 120


class BulkOrderResponse(BaseModel):
    id: int
    order_no: str
    cargo_name: str
    cargo_category_id: Optional[int] = None
    commodity_type: str
    weight_ton: float
    volume_teu: float
    batch_size_ton: float
    value_per_ton: float
    origin_node_id: int
    destination_node_id: int
    transship_limit: int
    time_window_h: float
    status: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class BulkOptimizationRequest(BaseModel):
    order_id: int
    ga_params: Optional[dict] = None


class BulkResultResponse(BaseModel):
    id: int
    order_id: int
    scheme_rank: int
    route_sequence: List[int]
    mode_sequence: List[str]
    total_cost: float
    transport_cost: float
    transship_cost: float
    hub_utilization: dict
    transship_count: int
    total_time_h: float
    total_distance_km: float
    total_carbon_kg: float
    route_segments: list
    convergence_data: list
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
