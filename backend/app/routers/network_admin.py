"""网络管理 API（管理员）"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.network import Node, Arc
from app.models.cargo import CargoCategory
from app.schemas.network import NodeCreate, NodeUpdate, ArcCreate

router = APIRouter()


# ===== 节点管理 =====
@router.get("/nodes")
def admin_list_nodes(db: Session = Depends(get_db)):
    """全部节点（含禁用）"""
    nodes = db.query(Node).all()
    return [n.to_dict() for n in nodes]


@router.post("/nodes")
def admin_create_node(data: NodeCreate, db: Session = Depends(get_db)):
    """新增节点"""
    if db.query(Node).filter(Node.code == data.code).first():
        raise HTTPException(status_code=400, detail=f"节点编码 {data.code} 已存在")
    node = Node(**data.model_dump())
    db.add(node)
    db.commit()
    db.refresh(node)
    return node.to_dict()


@router.put("/nodes/{node_id}")
def admin_update_node(node_id: int, data: NodeUpdate, db: Session = Depends(get_db)):
    """编辑节点"""
    node = db.query(Node).filter(Node.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, val in update_data.items():
        setattr(node, key, val)
    db.commit()
    db.refresh(node)
    return node.to_dict()


@router.delete("/nodes/{node_id}")
def admin_delete_node(node_id: int, db: Session = Depends(get_db)):
    """删除节点（软删除）"""
    node = db.query(Node).filter(Node.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")
    node.is_active = False
    db.commit()
    return {"message": "节点已禁用", "node_id": node_id}


# ===== 弧段管理 =====
@router.get("/arcs")
def admin_list_arcs(db: Session = Depends(get_db)):
    """全部弧段"""
    arcs = db.query(Arc).all()
    return [a.to_dict() for a in arcs]


@router.post("/arcs")
def admin_create_arc(data: ArcCreate, db: Session = Depends(get_db)):
    """新增弧段"""
    existing = db.query(Arc).filter(
        Arc.from_node_id == data.from_node_id,
        Arc.to_node_id == data.to_node_id,
        Arc.transport_mode == data.transport_mode,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="该弧段已存在")
    arc = Arc(**data.model_dump())
    db.add(arc)
    db.commit()
    db.refresh(arc)
    return arc.to_dict()


@router.put("/arcs/{arc_id}")
def admin_update_arc(arc_id: int, data: ArcCreate, db: Session = Depends(get_db)):
    """编辑弧段"""
    arc = db.query(Arc).filter(Arc.id == arc_id).first()
    if not arc:
        raise HTTPException(status_code=404, detail="弧段不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, val in update_data.items():
        setattr(arc, key, val)
    db.commit()
    return arc.to_dict()


@router.delete("/arcs/{arc_id}")
def admin_delete_arc(arc_id: int, db: Session = Depends(get_db)):
    """删除弧段"""
    arc = db.query(Arc).filter(Arc.id == arc_id).first()
    if not arc:
        raise HTTPException(status_code=404, detail="弧段不存在")
    arc.is_active = False
    db.commit()
    return {"message": "弧段已禁用"}


# ===== 货物品类管理 =====
@router.get("/cargo-categories")
def list_cargo_categories(db: Session = Depends(get_db)):
    """货物品类列表"""
    categories = db.query(CargoCategory).filter(CargoCategory.is_active == True).all()
    return [c.to_dict() for c in categories]


@router.post("/cargo-categories")
def create_cargo_category(data: dict, db: Session = Depends(get_db)):
    """新增货物品类"""
    cat = CargoCategory(**data)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat.to_dict()
