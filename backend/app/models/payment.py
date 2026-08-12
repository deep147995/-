"""支付与结算模型 — 全额/分期/信用支付"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class PaymentRecord(Base):
    """支付主记录"""
    __tablename__ = "payment_records"

    id = Column(Integer, primary_key=True, index=True)
    payment_no = Column(String(50), unique=True, nullable=False, index=True)
    shipment_id = Column(Integer, ForeignKey("shipments.id"), nullable=False, index=True)
    payer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    total_amount = Column(Float, nullable=False)
    paid_amount = Column(Float, default=0)
    payment_method = Column(String(30), default="bank_transfer")  # credit_card/bank_transfer/wechat/alipay
    payment_type = Column(String(20), default="full")  # full/installment/credit
    status = Column(String(20), default="pending")  # pending/partial_paid/paid/overdue/refunded
    # 分期相关
    installment_count = Column(Integer, default=0)
    installment_amount = Column(Float, default=0)
    paid_installments = Column(Integer, default=0)
    next_due_date = Column(DateTime, nullable=True)
    # 信用结算
    credit_days = Column(Integer, default=0)
    due_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    payer = relationship("User", foreign_keys=[payer_id])
    shipment = relationship("Shipment", foreign_keys=[shipment_id])
    installments = relationship("PaymentInstallment", back_populates="payment",
                                cascade="all, delete-orphan", order_by="PaymentInstallment.installment_no")

    def to_dict(self):
        return {
            "id": self.id,
            "payment_no": self.payment_no,
            "shipment_id": self.shipment_id,
            "shipment_no": self.shipment.shipment_no if self.shipment else "",
            "payer_id": self.payer_id,
            "payer_name": self.payer.company_name if self.payer else "",
            "total_amount": self.total_amount,
            "paid_amount": self.paid_amount,
            "remaining_amount": round(self.total_amount - self.paid_amount, 2),
            "payment_method": self.payment_method,
            "payment_method_label": _method_label(self.payment_method),
            "payment_type": self.payment_type,
            "payment_type_label": _type_label(self.payment_type),
            "status": self.status,
            "status_label": _status_label(self.status),
            "installment_count": self.installment_count,
            "installment_amount": self.installment_amount,
            "paid_installments": self.paid_installments,
            "next_due_date": self.next_due_date.isoformat() if self.next_due_date else None,
            "credit_days": self.credit_days,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "installments": [i.to_dict() for i in self.installments] if self.installments else [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class PaymentInstallment(Base):
    """分期还款明细"""
    __tablename__ = "payment_installments"

    id = Column(Integer, primary_key=True, index=True)
    payment_id = Column(Integer, ForeignKey("payment_records.id", ondelete="CASCADE"), nullable=False, index=True)
    installment_no = Column(Integer, nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String(20), default="pending")  # pending/paid/overdue
    due_date = Column(DateTime, nullable=True)
    paid_at = Column(DateTime, nullable=True)
    paid_method = Column(String(30), default="")
    transaction_id = Column(String(100), default="")

    payment = relationship("PaymentRecord", back_populates="installments")

    def to_dict(self):
        return {
            "id": self.id,
            "payment_id": self.payment_id,
            "installment_no": self.installment_no,
            "amount": self.amount,
            "status": self.status,
            "status_label": _status_label(self.status),
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "paid_at": self.paid_at.isoformat() if self.paid_at else None,
            "paid_method": self.paid_method,
            "transaction_id": self.transaction_id,
        }


def _method_label(m: str) -> str:
    _map = {
        "credit_card": "信用卡", "bank_transfer": "银行转账",
        "wechat": "微信支付", "alipay": "支付宝",
    }
    return _map.get(m, m)


def _type_label(t: str) -> str:
    _map = {"full": "全额支付", "installment": "分期付款", "credit": "信用结算"}
    return _map.get(t, t)


def _status_label(s: str) -> str:
    _map = {
        "pending": "待支付", "partial_paid": "部分支付",
        "paid": "已付清", "overdue": "已逾期", "refunded": "已退款",
    }
    return _map.get(s, s)
