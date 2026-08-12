"""需求预测 API — 基于历史订单数据预测未来需求"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from typing import Optional
from datetime import datetime, timedelta
from collections import defaultdict

from app.database import get_db
from app.models.user import User
from app.models.inquiry import Inquiry, Shipment
from app.models.prediction import DemandPrediction
from app.utils.auth import get_current_user

router = APIRouter()

# 预测参数
FORECAST_MONTHS = 6          # 预测未来6个月
DEFAULT_CONFIDENCE = 0.75
TOP_ROUTES = 6               # 热门线路数


def _simple_exp_smooth(values: list, alpha: float = 0.3):
    """简单指数平滑"""
    if not values:
        return values
    smoothed = [values[0]]
    for v in values[1:]:
        smoothed.append(alpha * v + (1 - alpha) * smoothed[-1])
    return smoothed


def _trend_forecast(historical: list, periods: int = FORECAST_MONTHS):
    """基于历史数据的简单趋势外推预测"""
    if not historical:
        return [0] * periods

    n = len(historical)
    # 线性回归: y = a + b*x
    xs = list(range(n))
    mean_x = sum(xs) / n
    mean_y = sum(historical) / n
    num = sum((xs[i] - mean_x) * (historical[i] - mean_y) for i in range(n))
    den = sum((x - mean_x) ** 2 for x in xs)
    slope = num / den if den != 0 else 0
    intercept = mean_y - slope * mean_x

    # 预测未来值（含轻微波动模拟）
    forecasts = []
    for i in range(periods):
        base = intercept + slope * (n + i)
        # 加入轻微季节性波动 (±10%)
        seasonal = 1.0 + 0.08 * (1 if i % 3 == 0 else -1 if i % 3 == 2 else 0)
        val = max(0, base * seasonal)
        forecasts.append(round(val, 2))
    return forecasts


def _compute_r2(actual: list, predicted: list):
    """计算拟合优度 R²"""
    if len(actual) < 2:
        return 0.5
    mean_y = sum(actual) / len(actual)
    ss_tot = sum((y - mean_y) ** 2 for y in actual)
    ss_res = sum((actual[i] - predicted[i]) ** 2 for i in range(min(len(actual), len(predicted))))
    if ss_tot == 0:
        return 0.8
    return max(0, min(1, 1 - ss_res / ss_tot))


# ====== 获取预测数据 ======
@router.get("/predictions/demand", summary="获取需求预测数据")
def get_demand_predictions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """返回预测看板所需的所有数据"""
    now = datetime.now()

    # 1. 读取已存储的预测结果，或实时计算
    predictions = db.query(DemandPrediction).order_by(
        DemandPrediction.period.desc()
    ).limit(100).all()

    # 2. 历史月度趋势（近12个月）
    trend_data = []
    for m in range(11, -1, -1):
        start = datetime(now.year, now.month, 1) - timedelta(days=m * 30)
        month_key = start.strftime("%Y-%m")
        end = datetime(start.year, start.month + 1, 1) if start.month < 12 else datetime(start.year + 1, 1, 1)

        inq_cnt = db.query(Inquiry).filter(
            Inquiry.created_at >= start, Inquiry.created_at < end
        ).count()
        ship_cnt = db.query(Shipment).filter(
            Shipment.created_at >= start, Shipment.created_at < end
        ).count()
        ship_data = db.query(
            func.coalesce(func.sum(Shipment.total_cost), 0),
        ).filter(
            Shipment.created_at >= start, Shipment.created_at < end,
        ).first()

        weight_data = db.query(Shipment).filter(
            Shipment.created_at >= start, Shipment.created_at < end,
        ).all()
        total_weight = 0.0
        for s in weight_data:
            cargo = s.get_cargo_info()
            w = (cargo.get("weight_ton", 0) or 0) if isinstance(cargo, dict) else 0
            total_weight += w

        trend_data.append({
            "period": month_key,
            "inquiry_count": inq_cnt,
            "shipment_count": ship_cnt,
            "total_weight": round(total_weight, 2),
            "total_cost": round(ship_data[0] or 0, 2),
            "is_predicted": False,
        })

    # 3. 整体预测
    hist_weights = [t["total_weight"] for t in trend_data]
    forecasts = _trend_forecast(hist_weights, FORECAST_MONTHS)
    hist_orders = [t["shipment_count"] for t in trend_data]
    order_forecasts = _trend_forecast(hist_orders, FORECAST_MONTHS)

    # 置信度
    smoothed = _simple_exp_smooth(hist_weights)
    confidence = round(_compute_r2(hist_weights, smoothed), 3)

    forecast_months = []
    for i, (vol, cnt) in enumerate(zip(forecasts, order_forecasts)):
        next_d = datetime(now.year, now.month, 1) + timedelta(days=(i + 1) * 30)
        forecast_months.append({
            "period": next_d.strftime("%Y-%m"),
            "predicted_volume": vol,
            "predicted_orders": cnt,
            "confidence": confidence,
            "historical_avg": round(sum(hist_weights) / max(len(hist_weights), 1), 2),
            "trend_factor": round(forecasts[-1] / max(hist_weights[-1], 0.01), 3) if hist_weights[-1] > 0 else 1.0,
            "is_predicted": True,
        })

    # 添加到趋势数据
    for fm in forecast_months:
        trend_data.append({
            "period": fm["period"],
            "inquiry_count": 0,
            "shipment_count": fm["predicted_orders"],
            "total_weight": fm["predicted_volume"],
            "total_cost": round(fm["predicted_volume"] * 200, 2),  # 估算运费
            "is_predicted": True,
        })

    # 4. 热门线路预测（基于历史 TOP 线路）
    all_shipments = db.query(Shipment).order_by(Shipment.created_at.desc()).limit(500).all()
    route_stats = defaultdict(lambda: {"count": 0, "total_weight": 0})
    for s in all_shipments:
        route = s.get_route_info()
        origin = route.get("origin_city", "") if isinstance(route, dict) else ""
        dest = route.get("dest_city", "") if isinstance(route, dict) else ""
        key = f"{origin}→{dest}"
        cargo = s.get_cargo_info()
        w = (cargo.get("weight_ton", 0) or 0) if isinstance(cargo, dict) else 0
        route_stats[key]["count"] += 1
        route_stats[key]["total_weight"] += w

    top_routes = sorted(route_stats.items(), key=lambda x: x[1]["count"], reverse=True)[:TOP_ROUTES]
    route_predictions = []
    for rk, rv in top_routes:
        avg_vol = rv["total_weight"] / max(rv["count"], 1)
        route_predictions.append({
            "route_name": rk,
            "order_count": rv["count"],
            "total_weight": round(rv["total_weight"], 2),
            "avg_volume_per_order": round(avg_vol, 2),
            "predicted_next_volume": round(avg_vol * 1.15, 2),  # 简单增长假设
        })

    # 5. 货物类型分布
    cargo_stats = defaultdict(int)
    for s in all_shipments:
        cargo = s.get_cargo_info()
        ct = cargo.get("cargo_type", "general") if isinstance(cargo, dict) else "general"
        cargo_stats[ct] += 1

    cargo_labels = {"general": "普通货物", "nonferrous": "有色金属", "machinery": "机械设备"}
    cargo_data = [
        {"cargo_type": ck, "label": cargo_labels.get(ck, ck), "count": cv}
        for ck, cv in sorted(cargo_stats.items(), key=lambda x: x[1], reverse=True)
    ]

    # 6. 建议行动
    suggestions = _generate_suggestions(trend_data, route_predictions, confidence)

    return {
        "trend": trend_data,
        "forecast": forecast_months,
        "top_routes": route_predictions,
        "cargo_distribution": cargo_data,
        "confidence": confidence,
        "suggestions": suggestions,
        "generated_at": now.isoformat(),
    }


def _generate_suggestions(trend: list, routes: list, confidence: float):
    """基于预测数据生成建议行动"""
    suggestions = []

    # 趋势判断
    if len(trend) >= 3:
        recent = [t["total_weight"] for t in trend[-6:] if not t.get("is_predicted")]
        if len(recent) >= 2:
            if recent[-1] > recent[0] * 1.1:
                suggestions.append({
                    "type": "capacity",
                    "title": "📈 需求增长趋势",
                    "detail": f"近半年运量增长约{((recent[-1]/max(recent[0],0.01)-1)*100):.0f}%，建议提前储备运力资源，关注热门线路的承运人覆盖。",
                })
            elif recent[-1] < recent[0] * 0.9:
                suggestions.append({
                    "type": "optimization",
                    "title": "📉 需求略有下降",
                    "detail": "近期运量有所回落，建议优化现有线路效率，降低空载率以控制运营成本。",
                })

    if confidence < 0.6:
        suggestions.append({
            "type": "data",
            "title": "⚠️ 数据量不足",
            "detail": "预测置信度偏低，建议积累更多历史订单数据后重新预测，以获得更准确的结果。",
        })

    if routes:
        top_route = routes[0]["route_name"]
        suggestions.append({
            "type": "route",
            "title": f"🔥 热门线路：{top_route}",
            "detail": f"该线路历史订单量最高，建议确保该线路有充足的运力和备选承运人，可考虑签订长期合作协议。",
        })

    suggestions.append({
        "type": "general",
        "title": "💡 运营建议",
        "detail": "建议每月初刷新需求预测，结合季节性波动调整运力计划。有色金属（郴州→上海）和机械设备（长沙→上海）是湖南省多式联运的传统优势线路。",
    })

    return suggestions


# ====== 刷新预测 ======
@router.post("/predictions/refresh", summary="重新计算并存储需求预测")
def refresh_predictions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除旧预测结果，重新计算并持久化"""
    now = datetime.now()

    # 清除旧预测
    db.query(DemandPrediction).delete()

    # 获取历史数据
    all_shipments = db.query(Shipment).order_by(Shipment.created_at.asc()).all()

    # 按月聚合
    monthly = defaultdict(lambda: {"weight": 0.0, "orders": 0})
    for s in all_shipments:
        if s.created_at:
            key = s.created_at.strftime("%Y-%m")
            cargo = s.get_cargo_info()
            w = (cargo.get("weight_ton", 0) or 0) if isinstance(cargo, dict) else 0
            monthly[key]["weight"] += w
            monthly[key]["orders"] += 1

    sorted_months = sorted(monthly.keys())
    weights = [monthly[k]["weight"] for k in sorted_months]
    orders = [monthly[k]["orders"] for k in sorted_months]

    # 预测
    vol_forecasts = _trend_forecast(weights, FORECAST_MONTHS)
    order_forecasts = _trend_forecast(orders, FORECAST_MONTHS)

    # 保存预测结果
    created = 0
    last_month = datetime(now.year, now.month, 1)
    for i in range(FORECAST_MONTHS):
        next_m = last_month + timedelta(days=(i + 1) * 30)
        period_key = next_m.strftime("%Y-%m")

        # 整体预测
        pred = DemandPrediction(
            period=period_key,
            route_name="",
            cargo_type="",
            predicted_volume=vol_forecasts[i],
            predicted_orders=order_forecasts[i],
            confidence=DEFAULT_CONFIDENCE,
            historical_avg=round(sum(weights) / max(len(weights), 1), 2),
            trend_factor=round(vol_forecasts[-1] / max(weights[-1], 0.01), 3) if weights and weights[-1] > 0 else 1.0,
        )
        db.add(pred)
        created += 1

    db.commit()

    return {
        "message": f"预测已刷新，生成 {created} 条预测记录（未来{FORECAST_MONTHS}个月）",
        "refreshed_at": now.isoformat(),
    }


# ====== 趋势数据 ======
@router.get("/predictions/trends", summary="获取历史趋势 + 预测趋势")
def get_trends(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取具体趋势数据点"""
    now = datetime.now()
    trends = []

    for m in range(11, -FORECAST_MONTHS - 1, -1):
        start = datetime(now.year, now.month, 1) - timedelta(days=m * 30)
        month_key = start.strftime("%Y-%m")
        is_pred = m < 0  # 负的 m 是未来月份

        if is_pred:
            end = start + timedelta(days=30)
            pred_records = db.query(DemandPrediction).filter(
                DemandPrediction.period == month_key,
                DemandPrediction.route_name == "",
            ).all()
            total_vol = sum(p.predicted_volume for p in pred_records)
            total_ord = sum(p.predicted_orders for p in pred_records)
            trends.append({
                "period": month_key,
                "inquiry_count": 0,
                "shipment_count": total_ord,
                "total_weight": round(total_vol, 2),
                "total_cost": round(total_vol * 200, 2),
                "is_predicted": True,
            })
        else:
            end = datetime(start.year, start.month + 1, 1) if start.month < 12 else datetime(start.year + 1, 1, 1)
            inq = db.query(Inquiry).filter(Inquiry.created_at >= start, Inquiry.created_at < end).count()
            ships = db.query(Shipment).filter(Shipment.created_at >= start, Shipment.created_at < end).all()
            total_w = 0.0
            total_c = 0.0
            for s in ships:
                cargo = s.get_cargo_info()
                total_w += (cargo.get("weight_ton", 0) or 0) if isinstance(cargo, dict) else 0
                total_c += (s.total_cost or 0)
            trends.append({
                "period": month_key,
                "inquiry_count": inq,
                "shipment_count": len(ships),
                "total_weight": round(total_w, 2),
                "total_cost": round(total_c, 2),
                "is_predicted": False,
            })

    return {"trends": trends, "generated_at": now.isoformat()}
