"""路径查询相关 Pydantic 模型"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class RouteSearchRequest(BaseModel):
    origin_city: str = Field(..., description="起点城市，如'郴州市'")
    dest_city: str = Field(..., description="终点城市，如'上海市'")
    cargo_type: str = Field(default="general", description="货物品类: general/nonferrous/machinery")
    weight_ton: float = Field(default=100, ge=1, le=100000, description="货物重量(吨)")
    max_transship: int = Field(default=3, ge=0, le=10, description="最大换装次数")


class RouteSegment(BaseModel):
    from_node_id: int
    from_node_name: str
    to_node_id: int
    to_node_name: str
    transport_mode: str
    mode_label: str
    distance_km: float
    transit_time_h: float
    cost_per_ton: float
    carbon_kg: float = 0


class CostBreakdown(BaseModel):
    transport_cost: float = 0    # 干线运费
    transship_cost: float = 0    # 换装费
    total_cost: float = 0        # 总费用
    total_time_h: float = 0      # 总时间
    total_distance_km: float = 0 # 总距离
    total_carbon_kg: float = 0   # 总碳排放
    transship_count: int = 0


class RouteResult(BaseModel):
    id: str = ""                              # 唯一标识
    name: str = ""                            # 方案名称
    origin_city: str = ""
    dest_city: str = ""
    path_nodes: List[int] = []                # 节点ID序列
    path_names: List[str] = []                # 节点名称序列
    mode_sequence: List[str] = []             # 运输方式序列
    mode_labels: List[str] = []               # 中文标签
    segments: List[RouteSegment] = []         # 详细分段
    cost: CostBreakdown = Field(default_factory=CostBreakdown)
    total_cost_per_ton: float = 0             # 元/吨
    total_time_h: float = 0
    transship_count: int = 0
    labels: List[str] = []                    # ["fastest", "cheapest", "most_reliable"]
    schedule_note: str = ""                   # 班期参考
    is_template: bool = False                 # 是否为预置模板


class RouteDetailResponse(BaseModel):
    route: RouteResult
    cost_breakdown_table: List[dict] = []     # 费用拆解明细
    timeline: List[dict] = []                 # 时间线
    schedule_reference: List[str] = []        # 班期参考


class CityOption(BaseModel):
    city: str
    node_ids: List[int]
    node_names: List[str]
