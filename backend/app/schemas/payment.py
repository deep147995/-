"""支付与结算相关 Pydantic 模型"""
from pydantic import BaseModel, Field
from typing import Optional


class PaymentCreate(BaseModel):
    """创建支付"""
    shipment_id: int = Field(..., description="运输订单ID")
    payment_method: str = Field(default="bank_transfer", description="credit_card/bank_transfer/wechat/alipay")
    payment_type: str = Field(default="full", description="full/installment/credit")
    installment_count: int = Field(default=0, ge=0, le=12, description="分期数 3/6/12")
    credit_days: int = Field(default=0, ge=0, le=90, description="信用天数 30/60/90")


class PayAction(BaseModel):
    """执行支付"""
    installment_no: Optional[int] = Field(None, description="指定分期号（分期支付时必填）")
