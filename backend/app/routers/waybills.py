"""电子运单管理 API — "一单制"标准运单 + 模拟区块链存证"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
import hashlib
import json
import random
from datetime import datetime

from app.database import get_db
from app.models.waybill import Waybill
from app.models.order import Order, OptimizationResult
from app.schemas.network import WaybillGenerateRequest

router = APIRouter()


def _generate_waybill_no() -> str:
    now = datetime.now()
    return f"WB{now.strftime('%Y%m%d%H%M')}{random.randint(100, 999)}"


def _compute_hash(content: str) -> str:
    """SHA-256 哈希（模拟区块链存证）"""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


@router.post("/waybills/generate")
def generate_waybill(req: WaybillGenerateRequest, db: Session = Depends(get_db)):
    """根据优化结果生成电子运单"""
    result = db.query(OptimizationResult).filter(OptimizationResult.id == req.result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="优化结果不存在")

    # 检查是否已生成运单
    existing = db.query(Waybill).filter(Waybill.result_id == req.result_id).first()
    if existing:
        return {"message": "运单已存在", "waybill": existing.to_dict()}

    # 构建运单内容
    waybill_content = {
        "waybill_no": _generate_waybill_no(),
        "shipper": req.shipper or "湖南省有色金属集团有限公司",
        "consignee": req.consignee or "上海有色金属贸易有限公司",
        "mto": "湘通智链多式联运平台",
        "container_type": req.container_type,
        "route": result.get_route_segments(),
        "total_cost": result.total_cost,
        "total_time_h": result.total_time_h,
        "total_carbon_kg": result.total_carbon_kg,
        "created_at": datetime.now().isoformat(),
    }

    # 计算哈希
    content_str = json.dumps(waybill_content, sort_keys=True, ensure_ascii=False)
    hash_sig = _compute_hash(content_str)

    waybill = Waybill(
        waybill_no=waybill_content["waybill_no"],
        order_id=result.order_id,
        result_id=req.result_id,
        shipper=waybill_content["shipper"],
        consignee=waybill_content["consignee"],
        mto=waybill_content["mto"],
        container_type=req.container_type,
        route_json=json.dumps(waybill_content["route"], ensure_ascii=False),
        hash_signature=hash_sig,
        status="issued",
    )
    db.add(waybill)
    db.commit()
    db.refresh(waybill)

    return {"message": "运单已生成", "waybill": waybill.to_dict(),
            "hash": hash_sig[:16] + "..."}


@router.get("/waybills")
def list_waybills(
    status: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """运单列表"""
    query = db.query(Waybill)
    if status:
        query = query.filter(Waybill.status == status)
    query = query.order_by(Waybill.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    return [w.to_dict() for w in query.all()]


@router.get("/waybills/{waybill_id}")
def get_waybill(waybill_id: int, db: Session = Depends(get_db)):
    """运单详情"""
    waybill = db.query(Waybill).filter(Waybill.id == waybill_id).first()
    if not waybill:
        raise HTTPException(status_code=404, detail="运单不存在")
    return waybill.to_dict()


@router.put("/waybills/{waybill_id}/status")
def update_waybill_status(waybill_id: int, status: str, db: Session = Depends(get_db)):
    """更新运单状态"""
    waybill = db.query(Waybill).filter(Waybill.id == waybill_id).first()
    if not waybill:
        raise HTTPException(status_code=404, detail="运单不存在")
    waybill.status = status
    if status == "issued":
        waybill.issued_at = datetime.now()
    db.commit()
    return waybill.to_dict()


@router.get("/waybills/{waybill_id}/verify")
def verify_waybill(waybill_id: int, db: Session = Depends(get_db)):
    """验证运单哈希完整性（模拟区块链验证）"""
    waybill = db.query(Waybill).filter(Waybill.id == waybill_id).first()
    if not waybill:
        raise HTTPException(status_code=404, detail="运单不存在")

    # 重新构建内容并计算哈希
    content = {
        "waybill_no": waybill.waybill_no,
        "shipper": waybill.shipper,
        "consignee": waybill.consignee,
        "mto": waybill.mto,
        "container_type": waybill.container_type,
        "route": waybill.get_route(),
        "created_at": waybill.created_at.isoformat() if waybill.created_at else "",
    }
    content_str = json.dumps(content, sort_keys=True, ensure_ascii=False)
    computed_hash = _compute_hash(content_str)

    is_valid = computed_hash == waybill.hash_signature

    return {
        "verified": is_valid,
        "stored_hash": waybill.hash_signature,
        "computed_hash": computed_hash,
        "status": "✅ 运单完整，未被篡改" if is_valid else "❌ 运单数据异常，请核查!",
    }
