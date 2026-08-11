"""优化相关 Pydantic Schemas"""
from pydantic import BaseModel, Field
from typing import Optional, List


class GAParams(BaseModel):
    """GA算法参数"""
    pop_size: int = Field(100, ge=10, le=500, description="种群规模")
    max_generations: int = Field(200, ge=20, le=1000, description="最大迭代代数")
    crossover_rate: float = Field(0.80, ge=0.1, le=1.0, description="交叉概率")
    mutation_rate: float = Field(0.15, ge=0.01, le=0.5, description="变异概率")
    elite_count: int = Field(5, ge=1, le=20, description="精英保留数")
    tournament_size: int = Field(3, ge=2, le=10, description="锦标赛规模")
    stagnation_limit: int = Field(30, ge=5, le=100, description="停滞停止代数")


class OptimizationRequest(BaseModel):
    """单批次优化请求"""
    order_id: int = Field(..., description="订单ID")
    ga_params: Optional[GAParams] = Field(None, description="GA参数(可选的覆盖)")


class CompareRequest(BaseModel):
    """多情景对比请求"""
    scenarios: List[dict] = Field(..., min_length=2, max_length=5, description="情景列表")
    ga_params: Optional[GAParams] = Field(None, description="GA参数")


class JointOptimizeRequest(BaseModel):
    """联合调度请求"""
    order_ids: List[int] = Field(..., min_length=2, max_length=5, description="联合订单ID列表")
    ga_params: Optional[GAParams] = Field(None)


class OptimizationTaskResponse(BaseModel):
    """优化任务状态"""
    task_id: str
    status: str  # queued/running/completed/failed
    progress: float = 0.0
    current_gen: int = 0
    total_generations: int = 0
    message: str = ""


class RouteSegment(BaseModel):
    from_node_id: int
    from_node_name: str
    to_node_id: int
    to_node_name: str
    mode: str
    distance_km: float
    time_h: float
    cost: float
    carbon_kg: float


class SchemeResponse(BaseModel):
    id: int
    order_id: int
    scheme_rank: int
    route_sequence: List[int]
    mode_sequence: List[str]
    total_cost: float
    transport_cost: float
    transship_cost: float
    time_cost: float
    damage_cost: float
    penalty_cost: float
    total_time_h: float
    total_distance_km: float
    total_carbon_kg: float
    convergence_data: List[dict]
    route_segments: List[dict]
    is_joint: bool
    related_order_ids: List[int]
    ga_params: dict

    class Config:
        from_attributes = True
