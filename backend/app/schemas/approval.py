"""多级审核相关 Pydantic 模型"""
from pydantic import BaseModel, Field
from typing import Optional


class SubmitApproval(BaseModel):
    """提交审核"""
    target_id: int = Field(..., description="订单ID")
    note: str = Field(default="", description="提交说明")


class ReviewAction(BaseModel):
    """审核操作"""
    action: str = Field(..., description="approved / rejected")
    comment: str = Field(default="", description="审核意见")
