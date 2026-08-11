"""环保追踪 API — 碳排放计算 + CBAM碳关税预估"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.order import OptimizationResult
from app.models.transport import EmissionFactor
from app.config import get_settings

router = APIRouter()


@router.get("/environment/carbon/{result_id}")
def get_carbon_emission(result_id: int, db: Session = Depends(get_db)):
    """获取优化方案的碳排放详情"""
    result = db.query(OptimizationResult).filter(OptimizationResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="结果不存在")

    segments = result.get_route_segments()
    mode_breakdown = {}
    for seg in segments:
        mode = seg.get("mode", "unknown")
        carbon = seg.get("carbon_kg", 0)
        if mode not in mode_breakdown:
            mode_breakdown[mode] = {"carbon_kg": 0, "distance_km": 0}
        mode_breakdown[mode]["carbon_kg"] += carbon
        mode_breakdown[mode]["distance_km"] += seg.get("distance_km", 0)

    # 与纯公路对比
    road_carbon = 0
    for seg in segments:
        road_carbon += 0.062 * seg.get("distance_km", 0) * (result.order.weight_ton if result.order else 100)
    carbon_saved = road_carbon - result.total_carbon_kg
    carbon_saved_pct = round(carbon_saved / road_carbon * 100, 1) if road_carbon > 0 else 0

    return {
        "result_id": result_id,
        "total_carbon_kg": result.total_carbon_kg,
        "road_equivalent_carbon_kg": round(road_carbon, 2),
        "carbon_saved_kg": round(carbon_saved, 2),
        "carbon_saved_pct": carbon_saved_pct,
        "mode_breakdown": mode_breakdown,
        "segments": segments,
    }


@router.get("/environment/cbam/{result_id}")
def get_cbam_estimate(result_id: int, db: Session = Depends(get_db)):
    """获取CBAM碳关税预估（针对EU出口方向）"""
    settings = get_settings()
    result = db.query(OptimizationResult).filter(OptimizationResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="结果不存在")

    # 碳排放因子
    factors = {f.mode_code: f for f in db.query(EmissionFactor).all()}

    segments = result.get_route_segments()
    cbam_detail = []
    total_cbam_eur = 0

    for seg in segments:
        mode = seg.get("mode", "road")
        carbon_kg = seg.get("carbon_kg", 0)
        factor = factors.get(mode)
        cbam_rate = factor.cbam_eur_per_ton_co2 if factor else 85.0
        # CBAM征收的是隐含碳排放
        carbon_ton = carbon_kg / 1000
        cbam_cost = carbon_ton * cbam_rate
        total_cbam_eur += cbam_cost
        cbam_detail.append({
            "mode": mode,
            "carbon_ton": round(carbon_ton, 4),
            "cbam_rate_eur_per_ton": cbam_rate,
            "cbam_cost_eur": round(cbam_cost, 2),
        })

    total_cbam_cny = total_cbam_eur * settings.eur_to_cny_rate

    return {
        "result_id": result_id,
        "total_carbon_ton": round(result.total_carbon_kg / 1000, 4),
        "cbam_carbon_price_eur": settings.cbam_carbon_price_eur,
        "eur_to_cny": settings.eur_to_cny_rate,
        "total_cbam_eur": round(total_cbam_eur, 2),
        "total_cbam_cny": round(total_cbam_cny, 2),
        "detail": cbam_detail,
        "note": "CBAM适用于出口欧盟的有色金属产品，以上为模拟估算值",
    }


@router.get("/environment/factors")
def get_emission_factors(db: Session = Depends(get_db)):
    """获取碳排放因子参考数据"""
    factors = db.query(EmissionFactor).all()
    return [f.to_dict() for f in factors]
