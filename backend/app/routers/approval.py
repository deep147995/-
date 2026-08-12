"""多级审核 API — 大额订单审核流程"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime

from app.database import get_db
from app.models.user import User
from app.models.inquiry import Shipment, Inquiry
from app.models.approval import ApprovalRecord, ApprovalStep
from app.schemas.approval import ReviewAction
from app.utils.auth import get_current_user
from app.utils.roles import require_admin

router = APIRouter()

# 大额订单审核阈值（元）
APPROVAL_THRESHOLD = 50000


def _create_approval(shipment: Shipment, db: Session) -> ApprovalRecord:
    """为订单创建2级审核流程"""
    approval = ApprovalRecord(
        target_type="shipment",
        target_id=shipment.id,
        target_no=shipment.shipment_no,
        submitter_id=shipment.shipper_id,
        total_cost=shipment.total_cost or 0,
        current_level=1,
        total_levels=2,
        status="pending",
    )
    db.add(approval)
    db.flush()

    # 创建两个审核步骤
    for lv, label in [(1, "一级审核"), (2, "二级审核（终审）")]:
        step = ApprovalStep(
            approval_id=approval.id,
            level=lv,
            level_label=label,
        )
        db.add(step)

    db.flush()
    return approval


# ====== 提交审核 ======
@router.post("/approvals/submit/{shipment_id}", summary="提交订单审核")
def submit_approval(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """托运人提交订单进入审核流程"""
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="运输订单不存在")

    # 权限检查：只有订单的托运人可以提交
    if shipment.shipper_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="只有订单托运人可提交审核")

    if shipment.status not in ("pending", "review_rejected"):
        raise HTTPException(status_code=400, detail=f"当前订单状态({shipment.status})不可提交审核")

    # 检查是否已有进行中的审核
    existing = db.query(ApprovalRecord).filter(
        ApprovalRecord.target_id == shipment_id,
        ApprovalRecord.status.in_(["pending", "level1_ok"]),
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="该订单已有审核流程正在进行中")

    # 创建审核流程
    approval = _create_approval(shipment, db)
    shipment.status = "pending_review"
    shipment.need_approval = True

    db.commit()
    db.refresh(approval)

    return {
        "message": "订单已提交审核，等待管理员审批",
        "approval": approval.to_dict(),
    }


# ====== 审核列表 ======
@router.get("/approvals", summary="审核列表")
def list_approvals(
    status: Optional[str] = Query(None, description="pending/level1_ok/approved/rejected"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """查看审核列表（admin 全部可见，普通用户只看自己提交的）"""
    q = db.query(ApprovalRecord)

    if current_user.role != "admin":
        q = q.filter(ApprovalRecord.submitter_id == current_user.id)
    if status:
        q = q.filter(ApprovalRecord.status == status)

    approvals = q.order_by(ApprovalRecord.created_at.desc()).limit(100).all()
    return [a.to_dict() for a in approvals]


# ====== 待审核数量 ======
@router.get("/approvals/pending-count", summary="待审核数量")
def pending_count(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """返回当前用户可见的待审核数量"""
    if current_user.role != "admin":
        cnt = db.query(ApprovalRecord).filter(
            ApprovalRecord.submitter_id == current_user.id,
            ApprovalRecord.status.in_(["pending", "level1_ok"]),
        ).count()
    else:
        cnt = db.query(ApprovalRecord).filter(
            ApprovalRecord.status.in_(["pending", "level1_ok"]),
        ).count()
    return {"pending_count": cnt}


# ====== 审核详情 ======
@router.get("/approvals/{approval_id}", summary="审核详情")
def get_approval(
    approval_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """查看审核详情（含审核步骤）"""
    approval = db.query(ApprovalRecord).filter(ApprovalRecord.id == approval_id).first()
    if not approval:
        raise HTTPException(status_code=404, detail="审核记录不存在")

    # 权限检查
    if current_user.role != "admin" and approval.submitter_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权查看该审核记录")

    result = approval.to_dict()

    # 附带订单摘要
    shipment = db.query(Shipment).filter(Shipment.id == approval.target_id).first()
    if shipment:
        result["shipment"] = shipment.to_dict()
        # 附上询价信息
        inquiry = db.query(Inquiry).filter(Inquiry.id == shipment.inquiry_id).first()
        if inquiry:
            result["inquiry"] = inquiry.to_dict()

    return result


# ====== 执行审核 ======
@router.post("/approvals/{approval_id}/review", summary="执行审核操作")
def review_approval(
    approval_id: int,
    body: ReviewAction,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """管理员执行审核操作（通过或驳回）"""
    approval = db.query(ApprovalRecord).filter(ApprovalRecord.id == approval_id).first()
    if not approval:
        raise HTTPException(status_code=404, detail="审核记录不存在")

    if body.action not in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="操作类型错误，应为 approved 或 rejected")

    if approval.status == "approved":
        raise HTTPException(status_code=400, detail="该审核已完成，不可重复操作")
    if approval.status == "rejected":
        raise HTTPException(status_code=400, detail="该审核已被驳回，不可重复操作")

    # 找到当前级别的审核步骤
    current_step = next(
        (s for s in approval.steps if s.level == approval.current_level and not s.action),
        None
    )
    if not current_step:
        raise HTTPException(status_code=400, detail="未找到可操作的审核步骤")

    # 执行操作
    current_step.approver_id = current_user.id
    current_step.approver_name = current_user.company_name or current_user.username
    current_step.action = body.action
    current_step.comment = body.comment
    current_step.acted_at = datetime.now()

    shipment = db.query(Shipment).filter(Shipment.id == approval.target_id).first()

    if body.action == "rejected":
        # 驳回：整个审核失败
        approval.status = "rejected"
        approval.updated_at = datetime.now()
        if shipment:
            shipment.status = "review_rejected"
            shipment.updated_at = datetime.now()
        db.commit()
        return {"message": "审核已驳回", "approval": approval.to_dict()}

    # 通过
    if approval.current_level >= approval.total_levels:
        # 已是最后一级，审核通过
        approval.status = "approved"
        approval.updated_at = datetime.now()
        if shipment:
            shipment.status = "pending"       # 正式生效，承运人可执行
            shipment.need_approval = False
            shipment.updated_at = datetime.now()
        db.commit()
        return {"message": "审核全部通过，订单已正式生效", "approval": approval.to_dict()}
    else:
        # 还有下一级
        approval.current_level += 1
        approval.status = "level1_ok"
        approval.updated_at = datetime.now()
        db.commit()
        return {"message": f"一级审核通过，进入二级审核（终审）", "approval": approval.to_dict()}
