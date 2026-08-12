"""报告导出相关 Pydantic 模型"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import date


class ReportFilter(BaseModel):
    """报告筛选条件"""
    start_date: Optional[str] = Field(None, description="开始日期 yyyy-mm-dd")
    end_date: Optional[str] = Field(None, description="结束日期 yyyy-mm-dd")
    status: Optional[str] = Field(None, description="订单状态")
    cargo_type: Optional[str] = Field(None, description="货物类型")
    origin_city: Optional[str] = Field(None, description="起运城市")
    dest_city: Optional[str] = Field(None, description="目的地城市")


class SummaryFilter(BaseModel):
    """月度汇总筛选"""
    year: Optional[int] = Field(None, description="年份")
    month: Optional[int] = Field(None, description="月份 1-12")
