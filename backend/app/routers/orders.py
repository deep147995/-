"""订单管理 API"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
import random

from app.database import get_db
from app.models.order import Order
from app.models.cargo import CargoCategory
from app.schemas.order import OrderCreate, OrderUpdate, OrderResponse

router = APIRouter()


def _generate_order_no() -> str:
    """生成订单编号: NF + 年月日 + 随机4位"""
    now = datetime.now()
    return f"NF{now.strftime('%Y%m%d%H%M')}{random.randint(1000, 9999)}"


@router.get("/orders", response_model=list[OrderResponse])
def list_orders(
    status: Optional[str] = Query(None, description="订单状态筛选"),
    keyword: Optional[str] = Query(None, description="搜索关键词"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """订单列表（分页、筛选、搜索）"""
    query = db.query(Order)
    if status:
        query = query.filter(Order.status == status)
    if keyword:
        query = query.filter(
            (Order.order_no.ilike(f"%{keyword}%")) |
            (Order.cargo_name.ilike(f"%{keyword}%"))
        )
    query = query.order_by(Order.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    return query.all()


@router.post("/orders", response_model=OrderResponse)
def create_order(data: OrderCreate, db: Session = Depends(get_db)):
    """创建新订单"""
    order = Order(
        order_no=_generate_order_no(),
        cargo_name=data.cargo_name,
        cargo_category_id=data.cargo_category_id,
        weight_ton=data.weight_ton,
        volume_teu=data.volume_teu,
        value_per_ton=data.value_per_ton,
        origin_node_id=data.origin_node_id,
        destination_node_id=data.destination_node_id,
        time_window_h=data.time_window_h,
        is_urgent=data.is_urgent,
        status="pending",
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.get("/orders/pool", response_model=list[OrderResponse])
def get_order_pool(db: Session = Depends(get_db)):
    """获取订单池（待优化列表）"""
    return db.query(Order).filter(
        Order.status.in_(["pending", "optimized"])
    ).order_by(Order.created_at.desc()).all()


@router.get("/orders/{order_id}", response_model=OrderResponse)
def get_order(order_id: int, db: Session = Depends(get_db)):
    """订单详情"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    return order


@router.put("/orders/{order_id}", response_model=OrderResponse)
def update_order(order_id: int, data: OrderUpdate, db: Session = Depends(get_db)):
    """更新订单"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, val in update_data.items():
        setattr(order, key, val)
    order.updated_at = datetime.now()
    db.commit()
    db.refresh(order)
    return order


@router.delete("/orders/{order_id}")
def delete_order(order_id: int, db: Session = Depends(get_db)):
    """删除订单"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    db.delete(order)
    db.commit()
    return {"message": "订单已删除", "order_id": order_id}


@router.post("/orders/batch-delete")
def batch_delete_orders(order_ids: list[int], db: Session = Depends(get_db)):
    """批量删除订单"""
    deleted = db.query(Order).filter(Order.id.in_(order_ids)).delete(synchronize_session=False)
    db.commit()
    return {"message": f"已删除{deleted}个订单", "count": deleted}
