"""支付与结算 API — 全额/分期/信用支付"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timedelta
import random

from app.database import get_db
from app.models.user import User
from app.models.inquiry import Shipment
from app.models.payment import PaymentRecord, PaymentInstallment
from app.schemas.payment import PaymentCreate, PayAction
from app.utils.auth import get_current_user
from app.utils.roles import require_shipper

router = APIRouter()


def _gen_payment_no() -> str:
    now = datetime.now()
    return f"PAY-{now.strftime('%Y%m%d')}-{random.randint(100, 999)}"


def _gen_txn_id() -> str:
    return f"TXN-{datetime.now().strftime('%Y%m%d%H%M%S')}-{random.randint(1000, 9999)}"


# ====== 创建支付记录 ======
@router.post("/payments/create", summary="创建支付记录")
def create_payment(
    body: PaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_shipper),
):
    """为运输订单创建支付记录，选择支付方式和计划"""
    shipment = db.query(Shipment).filter(Shipment.id == body.shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="运输订单不存在")
    if shipment.shipper_id != current_user.id:
        raise HTTPException(status_code=403, detail="不是您的订单")

    # 检查是否已有进行中的支付
    existing = db.query(PaymentRecord).filter(
        PaymentRecord.shipment_id == body.shipment_id,
        PaymentRecord.status.in_(["pending", "partial_paid"]),
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="该订单已有进行中的支付记录")

    # 验证分期数
    if body.payment_type == "installment":
        if body.installment_count not in (3, 6, 12):
            raise HTTPException(status_code=400, detail="分期数必须为 3/6/12")
        if shipment.total_cost < 50000:
            raise HTTPException(status_code=400, detail="订单金额低于¥50,000，不支持分期")

    # 验证信用天数
    if body.payment_type == "credit":
        if body.credit_days not in (30, 60, 90):
            raise HTTPException(status_code=400, detail="信用天数必须为 30/60/90")

    total = shipment.total_cost or 0
    now = datetime.now()

    payment = PaymentRecord(
        payment_no=_gen_payment_no(),
        shipment_id=shipment.id,
        payer_id=current_user.id,
        total_amount=total,
        paid_amount=0,
        payment_method=body.payment_method,
        payment_type=body.payment_type,
        status="pending",
    )

    if body.payment_type == "installment":
        count = body.installment_count
        each = round(total / count, 2)
        payment.installment_count = count
        payment.installment_amount = each
        payment.paid_installments = 0
        payment.next_due_date = now + timedelta(days=30)

        db.add(payment)
        db.flush()

        # 创建分期明细
        for i in range(1, count + 1):
            inst = PaymentInstallment(
                payment_id=payment.id,
                installment_no=i,
                amount=each,
                status="pending",
                due_date=now + timedelta(days=30 * i),
            )
            db.add(inst)

    elif body.payment_type == "credit":
        payment.credit_days = body.credit_days
        payment.due_date = now + timedelta(days=body.credit_days)
        payment.status = "pending"
        db.add(payment)

    else:
        # 全额支付
        payment.status = "pending"
        db.add(payment)

    db.commit()
    db.refresh(payment)

    msg = "支付记录已创建"
    if body.payment_type == "installment":
        msg = f"分期付款已创建：{body.installment_count}期，每期¥{payment.installment_amount:,.2f}"
    elif body.payment_type == "credit":
        msg = f"信用结算已创建：{body.credit_days}天后还款"

    return {
        "message": msg,
        "payment": payment.to_dict(),
    }


# ====== 支付列表 ======
@router.get("/payments", summary="支付记录列表")
def list_payments(
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """当前用户的支付记录"""
    q = db.query(PaymentRecord)
    if current_user.role in ("shipper", "admin"):
        q = q.filter(PaymentRecord.payer_id == current_user.id)
    else:
        q = q.filter(PaymentRecord.payer_id == current_user.id)
    if status:
        q = q.filter(PaymentRecord.status == status)
    payments = q.order_by(PaymentRecord.created_at.desc()).limit(100).all()
    return [p.to_dict() for p in payments]


# ====== 支付详情 ======
@router.get("/payments/{payment_id}", summary="支付详情")
def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    payment = db.query(PaymentRecord).filter(PaymentRecord.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="支付记录不存在")
    return payment.to_dict()


# ====== 执行支付 ======
@router.post("/payments/{payment_id}/pay", summary="执行支付（全额或单期）")
def execute_payment(
    payment_id: int,
    body: PayAction,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_shipper),
):
    """模拟执行支付"""
    payment = db.query(PaymentRecord).filter(PaymentRecord.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="支付记录不存在")
    if payment.payer_id != current_user.id:
        raise HTTPException(status_code=403, detail="不是您的支付记录")
    if payment.status == "paid":
        raise HTTPException(status_code=400, detail="该支付已完成")

    now = datetime.now()
    txn_id = _gen_txn_id()

    if payment.payment_type == "installment":
        if not body.installment_no:
            raise HTTPException(status_code=400, detail="分期支付请指定分期号")

        inst = db.query(PaymentInstallment).filter(
            PaymentInstallment.payment_id == payment_id,
            PaymentInstallment.installment_no == body.installment_no,
        ).first()
        if not inst:
            raise HTTPException(status_code=404, detail="未找到该分期")
        if inst.status == "paid":
            raise HTTPException(status_code=400, detail="该期已支付")

        # 执行支付
        inst.status = "paid"
        inst.paid_at = now
        inst.paid_method = payment.payment_method
        inst.transaction_id = txn_id

        payment.paid_amount += inst.amount
        payment.paid_installments += 1

        # 更新状态
        if payment.paid_installments >= payment.installment_count:
            payment.status = "paid"
            payment.next_due_date = None
        else:
            payment.status = "partial_paid"
            # 更新下期还款日
            next_inst = db.query(PaymentInstallment).filter(
                PaymentInstallment.payment_id == payment_id,
                PaymentInstallment.status == "pending",
            ).order_by(PaymentInstallment.installment_no).first()
            if next_inst:
                payment.next_due_date = next_inst.due_date

        db.commit()
        return {
            "message": f"第{body.installment_no}期支付成功",
            "payment": payment.to_dict(),
            "transaction_id": txn_id,
        }

    elif payment.payment_type == "credit":
        # 信用结算：一次性还清
        payment.paid_amount = payment.total_amount
        payment.status = "paid"
        payment.due_date = now
        db.commit()

        return {
            "message": "信用结算还款成功",
            "payment": payment.to_dict(),
            "transaction_id": txn_id,
        }

    else:
        # 全额支付
        payment.paid_amount = payment.total_amount
        payment.status = "paid"
        db.commit()

        return {
            "message": "支付成功",
            "payment": payment.to_dict(),
            "transaction_id": txn_id,
        }


# ====== 支付方式配置 ======
@router.get("/payments/methods", summary="可用的支付方式")
def payment_methods():
    """返回平台支持的支付方式配置"""
    return {
        "methods": [
            {"key": "bank_transfer", "label": "银行转账", "icon": "🏦",
             "desc": "支持对公/对私转账，到账时间 1-2 工作日"},
            {"key": "credit_card", "label": "信用卡", "icon": "💳",
             "desc": "支持 Visa/MasterCard/银联，即时到账"},
            {"key": "wechat", "label": "微信支付", "icon": "💚",
             "desc": "扫码支付，即时到账，限额 ¥50,000/笔"},
            {"key": "alipay", "label": "支付宝", "icon": "💙",
             "desc": "扫码支付，即时到账，支持大额认证支付"},
        ],
        "payment_types": [
            {"key": "full", "label": "全额支付", "desc": "一次性付清全部运费"},
            {"key": "installment", "label": "分期付款", "desc": "订单金额≥¥50,000可选，支持3/6/12期"},
            {"key": "credit", "label": "信用结算", "desc": "延后付款，支持30/60/90天信用期"},
        ],
        "installment_options": [
            {"count": 3, "label": "3期", "desc": "每期约¥{amount}，0手续费"},
            {"count": 6, "label": "6期", "desc": "每期约¥{amount}，0手续费"},
            {"count": 12, "label": "12期", "desc": "每期约¥{amount}，0手续费"},
        ],
        "credit_options": [
            {"days": 30, "label": "30天", "desc": "30天后还款，免息"},
            {"days": 60, "label": "60天", "desc": "60天后还款，免息"},
            {"days": 90, "label": "90天", "desc": "90天后还款，免息"},
        ],
    }
