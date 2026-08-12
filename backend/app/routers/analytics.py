"""客户数据分析中心 API — 历史订单分析、承运人对比、趋势、优化建议"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timedelta
from collections import defaultdict

from app.database import get_db
from app.models.user import User
from app.models.inquiry import Shipment, ShipmentEvent, Quotation
from app.utils.auth import get_current_user

router = APIRouter()


def _parse_date(d: Optional[str], default: datetime) -> datetime:
    if not d:
        return default
    try:
        return datetime.strptime(d, "%Y-%m-%d")
    except ValueError:
        return default


def _get_shipments(
    db: Session, user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    """获取指定用户指定日期范围内的运输订单"""
    now = datetime.now()
    start = _parse_date(start_date, now - timedelta(days=180))
    end = _parse_date(end_date, now)

    return db.query(Shipment).filter(
        Shipment.shipper_id == user_id,
        Shipment.created_at >= start,
        Shipment.created_at <= end,
    ).order_by(Shipment.created_at.desc()).all()


def _compute_delivery_days(shipment) -> Optional[float]:
    """计算实际运输天数（从创建到最后一个事件）"""
    if not shipment.events:
        return None
    last_event = max(shipment.events, key=lambda e: e.timestamp)
    if shipment.created_at:
        delta = last_event.timestamp - shipment.created_at
        return delta.total_seconds() / 3600 / 24
    return None


# ====== 1. 汇总指标 ======
@router.get("/analytics/overview", summary="客户汇总指标")
def get_overview(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """客户整体运营数据概览"""
    shipments = _get_shipments(db, current_user.id, start_date, end_date)

    total = len(shipments)
    if total == 0:
        return {
            "total_orders": 0, "total_cost": 0, "total_weight_ton": 0,
            "avg_cost_per_ton": 0, "avg_delivery_days": 0,
            "completed_orders": 0, "in_transit_orders": 0,
            "completion_rate": 0, "top_carrier": {}, "top_route": {},
            "cost_trend": "stable",
        }

    total_cost = sum(s.total_cost or 0 for s in shipments)
    total_weight = 0.0
    completed = 0
    in_transit = 0
    delivery_days = []
    cost_per_ton_list = []
    carrier_stats = defaultdict(lambda: {"orders": 0, "name": ""})
    route_stats = defaultdict(lambda: {"orders": 0})

    for s in shipments:
        cargo = s.get_cargo_info()
        w = (cargo.get("weight_ton", 0) or 0) if isinstance(cargo, dict) else 0
        total_weight += w
        if w > 0:
            cost_per_ton_list.append((s.total_cost or 0) / w)

        if s.status in ("delivered", "completed"):
            completed += 1
        elif s.status == "in_transit":
            in_transit += 1

        days = _compute_delivery_days(s)
        if days is not None:
            delivery_days.append(days)

        # 承运人统计
        c_name = s.carrier.company_name if s.carrier else "未知"
        if s.carrier_id:
            carrier_stats[s.carrier_id]["name"] = c_name
            carrier_stats[s.carrier_id]["orders"] += 1

        # 线路统计
        route = s.get_route_info()
        origin = route.get("origin_city", "") if isinstance(route, dict) else ""
        dest = route.get("dest_city", "") if isinstance(route, dict) else ""
        if origin and dest:
            rk = f"{origin}→{dest}"
            route_stats[rk]["orders"] += 1

    avg_cost = total_cost / total
    avg_weight = total_weight / total
    avg_cost_ton = total_cost / total_weight if total_weight > 0 else 0
    avg_days = sum(delivery_days) / len(delivery_days) if delivery_days else 0
    completion_rate = completed / total if total > 0 else 0

    # 最佳承运人和线路
    top_c = max(carrier_stats.items(), key=lambda x: x[1]["orders"]) if carrier_stats else (None, {})
    top_r = max(route_stats.items(), key=lambda x: x[1]["orders"]) if route_stats else (None, {})

    # 成本趋势（比较前后半段）
    mid = total // 2
    if mid > 2:
        first_half_avg = sum((s.total_cost or 0) for s in shipments[:mid]) / mid
        second_half_avg = sum((s.total_cost or 0) for s in shipments[mid:]) / (total - mid)
        if second_half_avg < first_half_avg * 0.95:
            trend = "down"
        elif second_half_avg > first_half_avg * 1.05:
            trend = "up"
        else:
            trend = "stable"
    else:
        trend = "stable"

    return {
        "total_orders": total,
        "total_cost": round(total_cost, 2),
        "total_weight_ton": round(total_weight, 2),
        "avg_cost_per_order": round(avg_cost, 2),
        "avg_cost_per_ton": round(avg_cost_ton, 2),
        "avg_delivery_days": round(avg_days, 1),
        "completed_orders": completed,
        "in_transit_orders": in_transit,
        "completion_rate": round(completion_rate, 3),
        "top_carrier": {"name": top_c[1].get("name", ""), "orders": top_c[1].get("orders", 0)} if top_c[0] else {},
        "top_route": {"name": top_r[0] or "", "orders": top_r[1].get("orders", 0)} if top_r[0] else {},
        "cost_trend": trend,
    }


# ====== 2. 承运人对比 ======
@router.get("/analytics/carriers", summary="承运人表现对比")
def get_carrier_performance(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """分析各承运人的服务表现"""
    shipments = _get_shipments(db, current_user.id, start_date, end_date)

    carrier_data = defaultdict(lambda: {
        "carrier_id": 0, "carrier_name": "",
        "total_orders": 0, "total_cost": 0, "total_weight": 0,
        "delivery_days": [], "completed_orders": 0,
        "on_time_count": 0, "total_with_deadline": 0,
        "routes": set(),
    })

    for s in shipments:
        cid = s.carrier_id or 0
        c_name = s.carrier.company_name if s.carrier else "未知承运人"
        cd = carrier_data[cid]
        cd["carrier_id"] = cid
        cd["carrier_name"] = c_name
        cd["total_orders"] += 1
        cd["total_cost"] += (s.total_cost or 0)
        cargo = s.get_cargo_info()
        w = (cargo.get("weight_ton", 0) or 0) if isinstance(cargo, dict) else 0
        cd["total_weight"] += w

        days = _compute_delivery_days(s)
        if days is not None:
            cd["delivery_days"].append(days)

        if s.status in ("delivered", "completed"):
            cd["completed_orders"] += 1

        # 准点率：对比 quotation.available_days
        if s.quotation_id:
            quotation = db.query(Quotation).filter(Quotation.id == s.quotation_id).first()
            if quotation and quotation.available_days:
                cd["total_with_deadline"] += 1
                if days is not None and days <= quotation.available_days:
                    cd["on_time_count"] += 1

        route = s.get_route_info()
        origin = route.get("origin_city", "") if isinstance(route, dict) else ""
        dest = route.get("dest_city", "") if isinstance(route, dict) else ""
        if origin and dest:
            cd["routes"].add(f"{origin}→{dest}")

    result = []
    for cd in carrier_data.values():
        n = cd["total_orders"]
        avg_days = sum(cd["delivery_days"]) / len(cd["delivery_days"]) if cd["delivery_days"] else 0
        on_time = cd["on_time_count"] / cd["total_with_deadline"] if cd["total_with_deadline"] > 0 else 0
        result.append({
            "carrier_id": cd["carrier_id"],
            "carrier_name": cd["carrier_name"],
            "total_orders": n,
            "total_cost": round(cd["total_cost"], 2),
            "total_weight": round(cd["total_weight"], 2),
            "avg_price_per_ton": round(cd["total_cost"] / cd["total_weight"], 2) if cd["total_weight"] > 0 else 0,
            "avg_delivery_days": round(avg_days, 1),
            "on_time_rate": round(on_time, 2),
            "completed_orders": cd["completed_orders"],
            "routes": sorted(cd["routes"]),
        })

    result.sort(key=lambda x: x["total_orders"], reverse=True)
    return result


# ====== 3. 线路分析 ======
@router.get("/analytics/routes", summary="线路效率分析")
def get_route_analysis(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """分析各线路的运输效率"""
    shipments = _get_shipments(db, current_user.id, start_date, end_date)

    route_data = defaultdict(lambda: {
        "order_count": 0, "total_cost": 0, "total_weight": 0,
        "total_distance": 0, "total_time": 0, "carriers": set(),
    })

    for s in shipments:
        route = s.get_route_info()
        origin = route.get("origin_city", "") if isinstance(route, dict) else ""
        dest = route.get("dest_city", "") if isinstance(route, dict) else ""
        if not origin or not dest:
            continue
        rk = f"{origin}→{dest}"
        rd = route_data[rk]
        rd["order_count"] += 1
        rd["total_cost"] += (s.total_cost or 0)
        cargo = s.get_cargo_info()
        w = (cargo.get("weight_ton", 0) or 0) if isinstance(cargo, dict) else 0
        rd["total_weight"] += w
        rd["total_distance"] += route.get("total_distance_km", 0) if isinstance(route, dict) else 0
        rd["total_time"] += route.get("total_time_h", 0) if isinstance(route, dict) else 0
        if s.carrier:
            rd["carriers"].add(s.carrier.company_name or "未知")

    result = []
    for rk, rd in route_data.items():
        parts = rk.split("→")
        n = rd["order_count"]
        result.append({
            "route_name": rk,
            "origin": parts[0] if len(parts) > 0 else "",
            "dest": parts[1] if len(parts) > 1 else "",
            "order_count": n,
            "total_cost": round(rd["total_cost"], 2),
            "total_weight": round(rd["total_weight"], 2),
            "avg_cost_per_ton": round(rd["total_cost"] / rd["total_weight"], 2) if rd["total_weight"] > 0 else 0,
            "avg_distance_km": round(rd["total_distance"] / n, 1) if n > 0 else 0,
            "avg_time_h": round(rd["total_time"] / n, 1) if n > 0 else 0,
            "carrier_count": len(rd["carriers"]),
            "carriers": sorted(rd["carriers"]),
        })

    result.sort(key=lambda x: x["order_count"], reverse=True)
    return result


# ====== 4. 月度趋势 ======
@router.get("/analytics/trends", summary="月度运营趋势")
def get_trends(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """月度运营趋势数据"""
    now = datetime.now()
    start = _parse_date(start_date, now - timedelta(days=365))
    end = _parse_date(end_date, now)

    shipments = db.query(Shipment).filter(
        Shipment.shipper_id == current_user.id,
        Shipment.created_at >= start,
        Shipment.created_at <= end,
    ).order_by(Shipment.created_at.asc()).all()

    monthly = defaultdict(lambda: {
        "order_count": 0, "total_weight": 0, "total_cost": 0,
        "delivery_days": [], "cost_per_ton_vals": [],
    })

    for s in shipments:
        if not s.created_at:
            continue
        key = s.created_at.strftime("%Y-%m")
        md = monthly[key]
        md["order_count"] += 1
        md["total_cost"] += (s.total_cost or 0)
        cargo = s.get_cargo_info()
        w = (cargo.get("weight_ton", 0) or 0) if isinstance(cargo, dict) else 0
        md["total_weight"] += w
        if w > 0:
            md["cost_per_ton_vals"].append((s.total_cost or 0) / w)

        days = _compute_delivery_days(s)
        if days is not None:
            md["delivery_days"].append(days)

    result = []
    for month_key in sorted(monthly.keys()):
        md = monthly[month_key]
        n = md["order_count"]
        result.append({
            "period": month_key,
            "order_count": n,
            "total_weight": round(md["total_weight"], 2),
            "total_cost": round(md["total_cost"], 2),
            "avg_delivery_days": round(sum(md["delivery_days"]) / len(md["delivery_days"]), 1) if md["delivery_days"] else 0,
            "avg_cost_per_ton": round(sum(md["cost_per_ton_vals"]) / len(md["cost_per_ton_vals"]), 2) if md["cost_per_ton_vals"] else 0,
        })

    return result


# ====== 5. 智能优化建议 ======
@router.get("/analytics/optimization", summary="智能优化建议")
def get_optimization_suggestions(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """基于数据分析生成优化建议"""
    shipments = _get_shipments(db, current_user.id, start_date, end_date)
    if len(shipments) < 3:
        return [{
            "type": "data", "title": "📊 数据积累中",
            "detail": "当前订单数量较少（<3单），积累更多订单后可获得更精准的优化建议。建议完整体验平台全流程。",
            "severity": "info", "action": "继续使用平台发布更多询价",
        }]

    suggestions = []

    # ---- 数据准备 ----
    carrier_stats = defaultdict(lambda: {"costs": [], "days": [], "orders": 0, "name": ""})
    route_stats = defaultdict(lambda: {"costs": [], "days": [], "orders": 0, "carriers": set()})

    for s in shipments:
        cid = s.carrier_id or "unknown"
        c_name = s.carrier.company_name if s.carrier else "未知"
        carrier_stats[cid]["name"] = c_name
        carrier_stats[cid]["orders"] += 1

        cargo = s.get_cargo_info()
        w = (cargo.get("weight_ton", 0) or 0) if isinstance(cargo, dict) else 0
        if w > 0:
            carrier_stats[cid]["costs"].append((s.total_cost or 0) / w)

        days = _compute_delivery_days(s)
        if days is not None:
            carrier_stats[cid]["days"].append(days)

        route = s.get_route_info()
        origin = route.get("origin_city", "") if isinstance(route, dict) else ""
        dest = route.get("dest_city", "") if isinstance(route, dict) else ""
        if origin and dest:
            rk = f"{origin}→{dest}"
            route_stats[rk]["orders"] += 1
            if w > 0:
                route_stats[rk]["costs"].append((s.total_cost or 0) / w)
            route_stats[rk]["carriers"].add(c_name)

    # ---- 建议 1: 承运人集中度分析 ----
    total_orders = len(shipments)
    for cid, cs in carrier_stats.items():
        share = cs["orders"] / total_orders
        if share > 0.6:
            suggestions.append({
                "type": "carrier",
                "title": f"⚠️ 承运人集中度过高：{cs['name']}",
                "detail": f"该承运人承接了您 {share*100:.0f}% 的订单（共{cs['orders']}单）。过度依赖单一承运人存在运力风险，建议引入备选承运人以增强议价能力和供应安全。",
                "severity": "warning",
                "action": f"前往询价大厅为后续订单寻找备选承运人",
            })

    # ---- 建议 2: 高成本承运人 ----
    if len(carrier_stats) >= 2:
        avg_costs = {}
        for cid, cs in carrier_stats.items():
            if cs["costs"]:
                avg_costs[cid] = sum(cs["costs"]) / len(cs["costs"])
        if avg_costs:
            overall_avg = sum(avg_costs.values()) / len(avg_costs)
            for cid, avg_c in avg_costs.items():
                if avg_c > overall_avg * 1.2 and carrier_stats[cid]["orders"] >= 2:
                    suggestions.append({
                        "type": "cost",
                        "title": f"💰 成本偏高：{carrier_stats[cid]['name']}",
                        "detail": f"该承运人平均单价 {avg_c:.1f} 元/吨，高于您的整体均值 {overall_avg:.1f} 元/吨（高出{(avg_c/overall_avg-1)*100:.0f}%）。",
                        "severity": "warning",
                        "action": f"考虑向其他承运人询价，或与该承运人协商更优惠的长期协议价",
                    })

    # ---- 建议 3: 慢速承运人 ----
    carrier_days = {}
    for cid, cs in carrier_stats.items():
        if cs["days"]:
            carrier_days[cid] = sum(cs["days"]) / len(cs["days"])
    if len(carrier_days) >= 2:
        overall_days = sum(carrier_days.values()) / len(carrier_days)
        for cid, avg_d in carrier_days.items():
            if avg_d > overall_days * 1.3 and carrier_stats[cid]["orders"] >= 2:
                suggestions.append({
                    "type": "time",
                    "title": f"🐢 时效偏慢：{carrier_stats[cid]['name']}",
                    "detail": f"该承运人平均运输 {avg_d:.1f} 天，慢于您的整体均值 {overall_days:.1f} 天（慢{(avg_d/overall_days-1)*100:.0f}%）。",
                    "severity": "warning",
                    "action": f"评估时效对您业务的影响，必要时切换至时效更优的承运人",
                })

    # ---- 建议 4: 高成本线路 ----
    route_costs = {}
    for rk, rs in route_stats.items():
        if rs["costs"] and rs["orders"] >= 2:
            route_costs[rk] = sum(rs["costs"]) / len(rs["costs"])
    if len(route_costs) >= 2:
        sorted_costs = sorted(route_costs.items(), key=lambda x: x[1], reverse=True)
        top_expensive = sorted_costs[:2]
        for rk, avg_c in top_expensive:
            if avg_c > 200:  # 超过200元/吨为高成本
                suggestions.append({
                    "type": "route",
                    "title": f"🔍 高成本线路：{rk}",
                    "detail": f"该线路平均成本 {avg_c:.1f} 元/吨，建议检查是否有更低成本的多式联运组合方案（如铁水联运替代纯公路）。",
                    "severity": "info",
                    "action": f"使用路径查询功能搜索 {rk} 的多式联运方案",
                })

    # ---- 建议 5: 季节性提醒 ----
    now = datetime.now()
    if now.month in (9, 10, 11):
        suggestions.append({
            "type": "seasonal",
            "title": "🍂 旺季预警：提前锁定运力",
            "detail": "秋冬是传统物流旺季，运力紧张、价格上浮。建议提前与核心承运人签订运力保障协议，锁定优惠价格。",
            "severity": "warning",
            "action": "近期集中发布下一季度询价，提前规划运力",
        })
    elif now.month in (1, 2):
        suggestions.append({
            "type": "seasonal",
            "title": "🧧 节后复工：运力逐步恢复",
            "detail": "春节后运力正在恢复，建议密切关注报价变化，抓住承运人竞争带来的价格窗口。",
            "severity": "info",
            "action": "关注询价大厅的报价动态",
        })

    # ---- 建议 6: 默认运营建议 ----
    if not suggestions:
        suggestions.append({
            "type": "general",
            "title": "✅ 运营状况良好",
            "detail": "当前各项指标表现均衡，暂无显著异常。继续保持多承运人策略，定期关注线路成本变化。",
            "severity": "info",
            "action": "每月定期查看数据分析报告",
        })

    # 限制建议数量
    return suggestions[:6]
