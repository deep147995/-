"""询价、报价、运输订单相关 Pydantic 模型"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ---- 询价单 ----
class InquiryCreate(BaseModel):
    cargo_name: str = Field(..., description="货物名称")
    cargo_type: str = Field(default="general", description="品类: general/nonferrous/machinery")
    weight_ton: float = Field(..., ge=1, description="重量(吨)")
    origin_city: str = Field(..., description="起点城市")
    dest_city: str = Field(..., description="终点城市")
    origin_node_id: Optional[int] = None
    dest_node_id: Optional[int] = None
    desired_price: Optional[float] = Field(None, description="期望价格(元/吨)")
    desired_time_h: Optional[float] = Field(None, description="期望时效(小时)")
    route_ref: Optional[dict] = Field(default_factory=dict, description="参考路径")


class InquiryResponse(BaseModel):
    id: int
    inquiry_no: str
    shipper_id: int
    shipper_name: Optional[str] = None
    cargo_name: str
    cargo_type: str
    weight_ton: float
    origin_city: str
    dest_city: str
    origin_node_id: Optional[int] = None
    dest_node_id: Optional[int] = None
    desired_price: Optional[float] = None
    desired_time_h: Optional[float] = None
    route_ref: dict = {}
    status: str
    quotation_count: int = 0
    quotations: List[dict] = []
    created_at: Optional[str] = None


# ---- 报价单 ----
class QuotationCreate(BaseModel):
    price_per_ton: float = Field(..., gt=0, description="报价(元/吨)")
    available_days: int = Field(default=3, ge=1, description="可执行天数")
    note: str = Field(default="", max_length=500)


class QuotationResponse(BaseModel):
    id: int
    inquiry_id: int
    carrier_id: int
    carrier_name: Optional[str] = None
    price_per_ton: float
    total_price: float
    available_days: int
    valid_until: Optional[str] = None
    note: str
    status: str
    created_at: Optional[str] = None


# ---- 运输订单 ----
class ShipmentCreate(BaseModel):
    inquiry_id: Optional[int] = None
    quotation_id: Optional[int] = None
    route_info: Optional[dict] = Field(default_factory=dict)
    cargo_info: Optional[dict] = Field(default_factory=dict)
    total_cost: float = 0


class ShipmentEventCreate(BaseModel):
    node_name: str = ""
    event_type: str = Field(default="departed", description="departed/arrived/transshipping/loaded/unloaded/exception")
    location: str = ""
    note: str = ""


class ShipmentResponse(BaseModel):
    id: int
    shipment_no: str
    inquiry_id: Optional[int] = None
    quotation_id: Optional[int] = None
    shipper_id: int
    shipper_name: Optional[str] = None
    carrier_id: Optional[int] = None
    carrier_name: Optional[str] = None
    route_info: dict = {}
    cargo_info: dict = {}
    total_cost: float = 0
    status: str
    events: List[dict] = []
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
