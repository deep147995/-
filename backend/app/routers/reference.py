"""参考数据 API（下拉选项等）"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.network import Node
from app.models.cargo import CargoCategory
from app.models.transport import TransportMode

router = APIRouter()


@router.get("/reference/nodes")
def get_node_options(db: Session = Depends(get_db)):
    """节点下拉选项"""
    nodes = db.query(Node).filter(Node.is_active == True).all()
    return [{"value": n.id, "label": f"{n.code} {n.name}", "city": n.city,
             "type": n.node_type} for n in nodes]


@router.get("/reference/cargo-types")
def get_cargo_options(db: Session = Depends(get_db)):
    """货物品类下拉选项"""
    cats = db.query(CargoCategory).filter(CargoCategory.is_active == True).all()
    return [{"value": c.id, "label": c.name, "default_value": c.default_value_per_ton,
             "code": c.category_code} for c in cats]


@router.get("/reference/transport-modes")
def get_transport_mode_params(db: Session = Depends(get_db)):
    """运输方式参数参考"""
    modes = db.query(TransportMode).all()
    return [m.to_dict() for m in modes]
