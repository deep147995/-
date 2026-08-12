"""询价与报价 API"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.models.user import User
from app.models.inquiry import Inquiry, Quotation, Shipment
from app.models.approval import ApprovalRecord, ApprovalStep
from app.schemas.inquiry import (
    InquiryCreate, InquiryResponse, QuotationCreate, QuotationResponse,
    ShipmentCreate,
)
from app.utils.auth import get_current_user
from app.utils.roles import require_shipper, require_carrier
from app.utils.helpers import gen_inquiry_no, gen_shipment_no

router = APIRouter()


# ---- 询价单 ----
@router.post("/inquiries", response_model=dict, summary="发布询价单（托运人）")
def create_inquiry(
    body: InquiryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_shipper),
):
    inquiry = Inquiry(
        inquiry_no=gen_inquiry_no(),
        shipper_id=current_user.id,
        cargo_name=body.cargo_name,
        cargo_type=body.cargo_type,
        weight_ton=body.weight_ton,
        origin_city=body.origin_city,
        dest_city=body.dest_city,
        origin_node_id=body.origin_node_id,
        dest_node_id=body.dest_node_id,
        desired_price=body.desired_price,
        desired_time_h=body.desired_time_h,
        route_ref=str(body.route_ref) if body.route_ref else "{}",
        status="open",
    )
    db.add(inquiry)
    db.commit()
    db.refresh(inquiry)
    return {"message": "询价单发布成功", "inquiry": inquiry.to_dict()}


@router.get("/inquiries", response_model=list, summary="我的询价单列表")
def list_inquiries(
    status: Optional[str] = Query(None, description="open/bidding/accepted/closed"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Inquiry)
    if current_user.role in ("shipper", "admin"):
        q = q.filter(Inquiry.shipper_id == current_user.id)
    elif current_user.role == "carrier":
        q = q.filter(Inquiry.status.in_(["open", "bidding"]))
    if status:
        q = q.filter(Inquiry.status == status)
    inquiries = q.order_by(Inquiry.created_at.desc()).all()
    return [inq.to_dict() for inq in inquiries]


@router.get("/inquiries/{inquiry_id}", response_model=dict, summary="询价单详情（含报价列表）")
def get_inquiry(
    inquiry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inquiry = db.query(Inquiry).filter(Inquiry.id == inquiry_id).first()
    if not inquiry:
        raise HTTPException(status_code=404, detail="询价单不存在")
    result = inquiry.to_dict()
    result["quotations"] = [q.to_dict() for q in inquiry.quotations]
    return result


# ---- 报价单 ----
@router.post("/inquiries/{inquiry_id}/quote", response_model=dict, summary="提交报价（承运人）")
def submit_quotation(
    inquiry_id: int,
    body: QuotationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_carrier),
):
    inquiry = db.query(Inquiry).filter(Inquiry.id == inquiry_id).first()
    if not inquiry:
        raise HTTPException(status_code=404, detail="询价单不存在")
    if inquiry.status not in ("open", "bidding"):
        raise HTTPException(status_code=400, detail="该询价单已不可报价")

    total_price = body.price_per_ton * inquiry.weight_ton
    quotation = Quotation(
        inquiry_id=inquiry_id,
        carrier_id=current_user.id,
        price_per_ton=body.price_per_ton,
        total_price=total_price,
        available_days=body.available_days,
        valid_until=datetime.now() + timedelta(days=body.available_days),
        note=body.note,
        status="pending",
    )
    db.add(quotation)
    # 更新询价单状态为"报价中"
    inquiry.status = "bidding"
    db.commit()
    db.refresh(quotation)
    return {"message": "报价提交成功", "quotation": quotation.to_dict()}


@router.post("/inquiries/{inquiry_id}/accept/{quote_id}", response_model=dict, summary="接受报价并生成运输订单（托运人）")
def accept_quotation(
    inquiry_id: int,
    quote_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_shipper),
):
    inquiry = db.query(Inquiry).filter(
        Inquiry.id == inquiry_id,
        Inquiry.shipper_id == current_user.id,
    ).first()
    if not inquiry:
        raise HTTPException(status_code=404, detail="询价单不存在")

    quotation = db.query(Quotation).filter(
        Quotation.id == quote_id,
        Quotation.inquiry_id == inquiry_id,
    ).first()
    if not quotation:
        raise HTTPException(status_code=404, detail="报价不存在")

    # 接受此报价，拒绝其他
    for q in inquiry.quotations:
        q.status = "accepted" if q.id == quote_id else "rejected"

    inquiry.status = "accepted"

    # 创建运输订单
    shipment = Shipment(
        shipment_no=gen_shipment_no(),
        inquiry_id=inquiry_id,
        quotation_id=quote_id,
        shipper_id=inquiry.shipper_id,
        carrier_id=quotation.carrier_id,
        route_info=inquiry.route_ref,
        cargo_info=str({
            "cargo_name": inquiry.cargo_name,
            "cargo_type": inquiry.cargo_type,
            "weight_ton": inquiry.weight_ton,
        }),
        total_cost=quotation.total_price,
        status="pending",
    )
    db.add(shipment)
    db.flush()  # 先获取 shipment.id

    # 大额订单（≥¥50,000）触发多级审核
    APPROVAL_THRESHOLD = 50000
    if quotation.total_price >= APPROVAL_THRESHOLD:
        shipment.status = "pending_review"
        shipment.need_approval = True

        approval = ApprovalRecord(
            target_type="shipment",
            target_id=shipment.id,
            target_no=shipment.shipment_no,
            submitter_id=inquiry.shipper_id,
            total_cost=quotation.total_price,
            current_level=1,
            total_levels=2,
            status="pending",
        )
        db.add(approval)
        db.flush()

        # 创建2级审核步骤
        for lv, label in [(1, "一级审核"), (2, "二级审核（终审）")]:
            step = ApprovalStep(
                approval_id=approval.id,
                level=lv,
                level_label=label,
            )
            db.add(step)

    db.commit()
    db.refresh(shipment)

    result = {
        "message": "报价已接受，运输订单已生成",
        "shipment": shipment.to_dict(),
    }

    # 如果触发了审核，附加提示
    if shipment.need_approval:
        result["message"] = "报价已接受，订单金额较大，已自动提交多级审核，请等待管理员审批"
        result["approval_required"] = True
        result["approval_id"] = approval.id

    return result


@router.post("/inquiries/{inquiry_id}/cancel-accept", response_model=dict, summary="取消已接受的报价（托运人回退）")
def cancel_accept(
    inquiry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_shipper),
):
    """托运人取消已接受的报价，回退询价单到报价中状态"""
    inquiry = db.query(Inquiry).filter(
        Inquiry.id == inquiry_id,
        Inquiry.shipper_id == current_user.id,
    ).first()
    if not inquiry:
        raise HTTPException(status_code=404, detail="询价单不存在")
    if inquiry.status != "accepted":
        raise HTTPException(status_code=400, detail="该询价单未处于已接受状态，无法取消")

    # 回退询价单状态
    inquiry.status = "bidding"

    # 回退所有报价状态
    for q in inquiry.quotations:
        q.status = "pending"

    # 取消关联的运输订单
    shipments = db.query(Shipment).filter(Shipment.inquiry_id == inquiry_id).all()
    for s in shipments:
        if s.status in ("pending", "in_transit"):
            s.status = "cancelled"
            s.updated_at = datetime.now()

    db.commit()
    return {"message": "已取消接受报价，询价单恢复为报价中状态"}


@router.get("/quotations", response_model=list, summary="我的报价列表（承运人）")
def list_quotations(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_carrier),
):
    quotes = db.query(Quotation).filter(
        Quotation.carrier_id == current_user.id,
    ).order_by(Quotation.created_at.desc()).all()
    return [q.to_dict() for q in quotes]
