"""订单相关 Pydantic Schemas"""
from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, Any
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
    cargo_category_id: Optional[int] = None
    cargo_category_name: Optional[str] = None
    weight_ton: float
    volume_teu: float = 0
    value_per_ton: float
    origin_node_id: int
    origin_name: Optional[str] = None
    destination_node_id: int
    destination_name: Optional[str] = None
    time_window_h: float = 72
    is_urgent: bool = False
    status: str = "pending"
    created_at: Optional[Any] = None
    updated_at: Optional[Any] = None

    class Config:
        from_attributes = True

    @model_validator(mode="before")
    @classmethod
    def populate_names(cls, data: Any) -> Any:
        """从关联对象自动填充名称字段"""
        if hasattr(data, "cargo_category") and data.cargo_category:
            object.__setattr__(data, "cargo_category_name", data.cargo_category.name)
        if hasattr(data, "origin_node") and data.origin_node:
            object.__setattr__(data, "origin_name", data.origin_node.name)
        if hasattr(data, "destination_node") and data.destination_node:
            object.__setattr__(data, "destination_name", data.destination_node.name)
        return data
