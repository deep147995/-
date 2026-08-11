"""订单相关 Pydantic Schemas"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class OrderCreate(BaseModel):
    cargo_name: str = Field(..., description="货物名称")
    cargo_category_id: Optional[int] = Field(None, description="货物品类ID")
    weight_ton: float = Field(..., gt=0, description="货物重量(吨)")
    volume_teu: float = Field(0, ge=0, description="体积(TEU)")
    value_per_ton: float = Field(..., gt=0, description="货值(元/吨)")
    origin_node_id: int = Field(..., description="起点节点ID")
    destination_node_id: int = Field(..., description="终点节点ID")
    time_window_h: float = Field(72, gt=0, description="时效窗口(小时)")
    is_urgent: bool = Field(False, description="是否紧急")


class OrderUpdate(BaseModel):
    cargo_name: Optional[str] = None
    weight_ton: Optional[float] = None
    volume_teu: Optional[float] = None
    value_per_ton: Optional[float] = None
    time_window_h: Optional[float] = None
    is_urgent: Optional[bool] = None
    status: Optional[str] = None


class OrderResponse(BaseModel):
    id: int
    order_no: str
    cargo_name: str
    cargo_category_id: Optional[int]
    cargo_category_name: Optional[str]
    weight_ton: float
    volume_teu: float
    value_per_ton: float
    origin_node_id: int
    origin_name: Optional[str]
    destination_node_id: int
    destination_name: Optional[str]
    time_window_h: float
    is_urgent: bool
    status: str
    created_at: Optional[str]
    updated_at: Optional[str]

    class Config:
        from_attributes = True
