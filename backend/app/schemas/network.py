"""网络管理 Schemas"""
from pydantic import BaseModel, Field
from typing import Optional


class NodeCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=10)
    name: str = Field(..., min_length=1, max_length=100)
    city: str = Field(..., max_length=50)
    node_type: str = Field("transshipment")
    facility_type: str = Field("warehouse")
    lat: float
    lng: float
    capacity_rail: float = 0
    capacity_water: float = 0
    capacity_road: float = 0
    transship_time_rw: float = 0
    transship_time_rr: float = 0
    transship_time_ww: float = 0
    transship_cost_rw: float = 0
    transship_cost_rr: float = 0
    transship_cost_ww: float = 0


class NodeUpdate(BaseModel):
    name: Optional[str] = None
    city: Optional[str] = None
    node_type: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    capacity_rail: Optional[float] = None
    capacity_water: Optional[float] = None
    capacity_road: Optional[float] = None
    status: Optional[str] = None
    current_queue_h: Optional[float] = None


class ArcCreate(BaseModel):
    from_node_id: int
    to_node_id: int
    transport_mode: str = Field(..., pattern="^(road|rail|waterway)$")
    distance_km: float = Field(..., gt=0)
    transit_time_h: float = Field(..., gt=0)
    cost_per_teu: float = Field(..., gt=0)
    cost_per_ton: float = Field(..., gt=0)
    speed_kmh: float = Field(..., gt=0)
    carbon_factor: float = Field(0.062, ge=0)


class WaybillGenerateRequest(BaseModel):
    result_id: int = Field(..., description="优化结果ID")
    shipper: str = Field("", description="托运人")
    consignee: str = Field("", description="收货人")
    container_type: str = Field("40尺标准柜", description="箱型")
