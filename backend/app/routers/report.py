"""报告导出 API — 订单信息报告、月度运营汇总"""
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from typing import Optional
from datetime import datetime, date
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side, numbers
from openpyxl.utils import get_column_letter

from app.database import get_db
from app.models.user import User
from app.models.inquiry import Inquiry, Shipment
from app.utils.auth import get_current_user

router = APIRouter()

# ---- 样式常量 ----
HEADER_FONT = Font(name="微软雅黑", bold=True, size=11, color="FFFFFF")
HEADER_FILL = PatternFill(start_color="1A73E8", end_color="1A73E8", fill_type="solid")
HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)
CELL_ALIGN = Alignment(vertical="center", wrap_text=True)
THIN_BORDER = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"), bottom=Side(style="thin"),
)
SUMMARY_FILL = PatternFill(start_color="E8F0FE", end_color="E8F0FE", fill_type="solid")
SUMMARY_FONT = Font(name="微软雅黑", bold=True, size=11)


def _style_header(ws, cols: list, row: int = 1):
    """写入表头并设置样式"""
    for c, title in enumerate(cols, 1):
        cell = ws.cell(row=row, column=c, value=title)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGN
        cell.border = THIN_BORDER


def _style_cell(ws, row: int, col: int, value):
    cell = ws.cell(row=row, column=col, value=value)
    cell.alignment = CELL_ALIGN
    cell.border = THIN_BORDER
    return cell


def _auto_width(ws, min_w=10, max_w=36):
    for col_cells in ws.columns:
        col_letter = get_column_letter(col_cells[0].column)
        lengths = []
        for cell in col_cells:
            if cell.value:
                lengths.append(len(str(cell.value)))
        best = min(max(max(lengths) + 2 if lengths else min_w, min_w), max_w)
        ws.column_dimensions[col_letter].width = best


# ====== 订单明细报表 ======
@router.get("/reports/orders", summary="导出订单明细报表 Excel")
def export_orders(
    start_date: Optional[str] = Query(None, description="yyyy-mm-dd"),
    end_date: Optional[str] = Query(None, description="yyyy-mm-dd"),
    status: Optional[str] = Query(None),
    cargo_type: Optional[str] = Query(None),
    origin_city: Optional[str] = Query(None),
    dest_city: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """导出订单明细 Excel 报表"""
    # 构建查询
    q = db.query(Shipment)

    # 角色过滤
    if current_user.role == "shipper":
        q = q.filter(Shipment.shipper_id == current_user.id)
    elif current_user.role == "carrier":
        q = q.filter(Shipment.carrier_id == current_user.id)

    if status:
        q = q.filter(Shipment.status == status)
    if start_date:
        try:
            sd = datetime.strptime(start_date, "%Y-%m-%d")
            q = q.filter(Shipment.created_at >= sd)
        except ValueError:
            pass
    if end_date:
        try:
            ed = datetime.strptime(end_date, "%Y-%m-%d")
            q = q.filter(Shipment.created_at <= ed)
        except ValueError:
            pass

    shipments = q.order_by(Shipment.created_at.desc()).all()

    # cargo_type / origin / dest 在 Python 侧过滤（JSON 字段）
    if cargo_type:
        shipments = [
            s for s in shipments
            if s.get_cargo_info().get("cargo_type", "") == cargo_type
        ]
    if origin_city:
        shipments = [
            s for s in shipments
            if s.get_route_info().get("origin_city", "").find(origin_city) >= 0
        ]
    if dest_city:
        shipments = [
            s for s in shipments
            if s.get_route_info().get("dest_city", "").find(dest_city) >= 0
        ]

    wb = Workbook()

    # ---- Sheet 1: 订单明细 ----
    ws1 = wb.active
    ws1.title = "订单明细"

    headers = ["订单号", "托运方", "承运方", "起运地", "目的地", "货物名称", "货物类型",
               "重量(吨)", "总费用(元)", "状态", "创建时间", "更新时间"]
    _style_header(ws1, headers)

    status_map = {
        "pending": "待发运", "in_transit": "运输中", "delivered": "已送达",
        "completed": "已完成", "cancelled": "已取消",
        "pending_review": "待审核", "review_rejected": "审核驳回",
    }

    total_weight = 0.0
    total_cost = 0.0
    for i, s in enumerate(shipments):
        r = i + 2
        cargo = s.get_cargo_info()
        route = s.get_route_info()
        if isinstance(cargo, dict):
            cargo_name = cargo.get("cargo_name", "")
            cargo_type_val = cargo.get("cargo_type", "")
            weight = cargo.get("weight_ton", 0) or 0
        else:
            cargo_name = str(cargo)
            cargo_type_val = ""
            weight = 0

        origin = route.get("origin_city", "") if isinstance(route, dict) else ""
        dest = route.get("dest_city", "") if isinstance(route, dict) else ""

        vals = [
            s.shipment_no,
            s.shipper.company_name if s.shipper else "",
            s.carrier.company_name if s.carrier else "",
            origin, dest, cargo_name, cargo_type_val,
            weight, s.total_cost or 0,
            status_map.get(s.status, s.status),
            s.created_at.strftime("%Y-%m-%d %H:%M") if s.created_at else "",
            s.updated_at.strftime("%Y-%m-%d %H:%M") if s.updated_at else "",
        ]
        for c, v in enumerate(vals, 1):
            _style_cell(ws1, r, c, v)

        total_weight += weight
        total_cost += (s.total_cost or 0)

    # 汇总行
    sum_row = len(shipments) + 2
    for c in range(1, len(headers) + 1):
        cell = ws1.cell(row=sum_row, column=c)
        cell.fill = SUMMARY_FILL
        cell.font = SUMMARY_FONT
        cell.border = THIN_BORDER
        cell.alignment = CELL_ALIGN
    ws1.cell(row=sum_row, column=1, value=f"合计：{len(shipments)} 条记录")
    ws1.cell(row=sum_row, column=8, value=round(total_weight, 2))
    ws1.cell(row=sum_row, column=9, value=round(total_cost, 2))

    _auto_width(ws1)

    # ---- Sheet 2: 线路统计 ----
    ws2 = wb.create_sheet("线路统计")
    route_headers = ["线路", "订单数", "总运量(吨)", "总运费(元)", "平均运费(元/吨)", "平均时效(h)"]
    _style_header(ws2, route_headers)

    # 聚合线路
    route_agg = {}
    for s in shipments:
        route = s.get_route_info()
        origin = route.get("origin_city", "") if isinstance(route, dict) else ""
        dest = route.get("dest_city", "") if isinstance(route, dict) else ""
        key = f"{origin} → {dest}"
        if key not in route_agg:
            route_agg[key] = {"count": 0, "total_weight": 0, "total_cost": 0, "total_time": 0}
        cargo = s.get_cargo_info()
        weight = (cargo.get("weight_ton", 0) or 0) if isinstance(cargo, dict) else 0
        time_h = route.get("total_time_h", 0) if isinstance(route, dict) else 0
        route_agg[key]["count"] += 1
        route_agg[key]["total_weight"] += weight
        route_agg[key]["total_cost"] += (s.total_cost or 0)
        route_agg[key]["total_time"] += time_h

    sorted_routes = sorted(route_agg.items(), key=lambda x: x[1]["total_cost"], reverse=True)
    for i, (rk, rv) in enumerate(sorted_routes):
        r = i + 2
        vals = [
            rk, rv["count"], round(rv["total_weight"], 2), round(rv["total_cost"], 2),
            round(rv["total_cost"] / rv["total_weight"], 2) if rv["total_weight"] > 0 else 0,
            round(rv["total_time"] / rv["count"], 1) if rv["count"] > 0 else 0,
        ]
        for c, v in enumerate(vals, 1):
            _style_cell(ws2, r, c, v)

    _auto_width(ws2)

    # ---- Sheet 3: 月度趋势 ----
    ws3 = wb.create_sheet("月度趋势")
    trend_headers = ["月份", "询价数", "成交订单数", "总运量(吨)", "总运费(元)"]
    _style_header(ws3, trend_headers)

    # 近12个月聚合
    monthly_ship = {}
    monthly_inq = {}
    for s in shipments:
        if s.created_at:
            key = s.created_at.strftime("%Y-%m")
            monthly_ship[key] = monthly_ship.get(key, {"count": 0, "weight": 0, "cost": 0})
            cargo = s.get_cargo_info()
            weight = (cargo.get("weight_ton", 0) or 0) if isinstance(cargo, dict) else 0
            monthly_ship[key]["count"] += 1
            monthly_ship[key]["weight"] += weight
            monthly_ship[key]["cost"] += (s.total_cost or 0)

    # 获取12个最近月份
    all_inquiries = db.query(Inquiry).all()
    for inq in all_inquiries:
        if inq.created_at:
            key = inq.created_at.strftime("%Y-%m")
            monthly_inq[key] = monthly_inq.get(key, 0) + 1

    all_months = sorted(set(list(monthly_ship.keys()) + list(monthly_inq.keys())), reverse=True)[:12]
    all_months.reverse()

    for i, month_key in enumerate(all_months):
        r = i + 2
        s_data = monthly_ship.get(month_key, {"count": 0, "weight": 0, "cost": 0})
        vals = [
            month_key,
            monthly_inq.get(month_key, 0),
            s_data["count"],
            round(s_data["weight"], 2),
            round(s_data["cost"], 2),
        ]
        for c, v in enumerate(vals, 1):
            _style_cell(ws3, r, c, v)

    _auto_width(ws3)

    # 输出到 BytesIO
    output = BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f"订单报表_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# ====== 月度运营汇总 ======
@router.get("/reports/summary", summary="导出月度运营汇总 Excel")
def export_summary(
    year: Optional[int] = Query(None),
    month: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """导出月度运营汇总报表"""
    now = datetime.now()
    if not year:
        year = now.year
    if not month:
        month = now.month

    start_d = datetime(year, month, 1)
    if month == 12:
        end_d = datetime(year + 1, 1, 1)
    else:
        end_d = datetime(year, month + 1, 1)

    # 当月数据
    shipments = db.query(Shipment).filter(
        Shipment.created_at >= start_d,
        Shipment.created_at < end_d,
    ).all()

    inquiries = db.query(Inquiry).filter(
        Inquiry.created_at >= start_d,
        Inquiry.created_at < end_d,
    ).all()

    total_shipments = len(shipments)
    total_inquiries = len(inquiries)
    total_weight = sum(
        (s.get_cargo_info().get("weight_ton", 0) or 0) if isinstance(s.get_cargo_info(), dict) else 0
        for s in shipments
    )
    total_revenue = sum(s.total_cost or 0 for s in shipments)
    delivered = sum(1 for s in shipments if s.status in ("delivered", "completed"))
    in_transit = sum(1 for s in shipments if s.status == "in_transit")

    # 线路分布
    route_dist = {}
    cargo_dist = {}
    for s in shipments:
        route = s.get_route_info()
        origin = route.get("origin_city", "") if isinstance(route, dict) else ""
        dest = route.get("dest_city", "") if isinstance(route, dict) else ""
        key = f"{origin}→{dest}"
        route_dist[key] = route_dist.get(key, 0) + 1

        cargo = s.get_cargo_info()
        ct = cargo.get("cargo_type", "general") if isinstance(cargo, dict) else "general"
        cargo_dist[ct] = cargo_dist.get(ct, 0) + 1

    wb = Workbook()
    ws = wb.active
    ws.title = f"{year}年{month}月运营汇总"

    # 标题
    ws.merge_cells("A1:D1")
    title_cell = ws.cell(row=1, column=1, value=f"{year}年{month}月 多式联运平台运营汇总报告")
    title_cell.font = Font(name="微软雅黑", bold=True, size=16, color="1A73E8")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 36

    # ---- 核心指标 ----
    ws.merge_cells("A3:D3")
    ws.cell(row=3, column=1, value="📊 核心运营指标").font = Font(name="微软雅黑", bold=True, size=13)

    metrics = [
        ("当月询价数", f"{total_inquiries} 条"),
        ("当月运输订单数", f"{total_shipments} 条"),
        ("总运量", f"{total_weight:.1f} 吨"),
        ("总运费收入", f"¥{total_revenue:,.0f}"),
        ("已送达订单", f"{delivered} 条"),
        ("在途订单", f"{in_transit} 条"),
        ("送达率", f"{delivered / total_shipments * 100:.1f}%" if total_shipments > 0 else "N/A"),
    ]
    for i, (label, val) in enumerate(metrics):
        r = 4 + i
        c1 = ws.cell(row=r, column=1, value=label)
        c1.font = Font(name="微软雅黑", bold=True, size=11)
        c1.border = THIN_BORDER
        c1.alignment = CELL_ALIGN
        ws.merge_cells(f"B{r}:D{r}")
        c2 = ws.cell(row=r, column=2, value=val)
        c2.font = Font(name="微软雅黑", size=11, color="1A73E8")
        c2.border = THIN_BORDER
        c2.alignment = CELL_ALIGN

    # ---- 线路分布 ----
    route_start = 13
    ws.merge_cells(f"A{route_start}:D{route_start}")
    ws.cell(row=route_start, column=1, value="🗺️ 热门线路 TOP5").font = Font(name="微软雅黑", bold=True, size=13)

    top_routes = sorted(route_dist.items(), key=lambda x: x[1], reverse=True)[:5]
    route_headers = ["线路", "订单数", "占比", ""]
    _style_header(ws, route_headers, row=route_start + 1)

    for i, (rk, rv) in enumerate(top_routes):
        r = route_start + 2 + i
        pct = f"{rv / total_shipments * 100:.1f}%" if total_shipments > 0 else "0%"
        for c, v in enumerate([rk, rv, pct, ""], 1):
            _style_cell(ws, r, c, v)

    # ---- 货物分布 ----
    cargo_start = route_start + 2 + len(top_routes) + 1
    ws.merge_cells(f"A{cargo_start}:D{cargo_start}")
    ws.cell(row=cargo_start, column=1, value="📦 货物类型分布").font = Font(name="微软雅黑", bold=True, size=13)

    cargo_labels = {"general": "普通货物", "nonferrous": "有色金属", "machinery": "机械设备"}
    cargo_headers = ["货物类型", "订单数", "占比", ""]
    _style_header(ws, cargo_headers, row=cargo_start + 1)

    sorted_cargo = sorted(cargo_dist.items(), key=lambda x: x[1], reverse=True)
    for i, (ck, cv) in enumerate(sorted_cargo):
        r = cargo_start + 2 + i
        pct = f"{cv / total_shipments * 100:.1f}%" if total_shipments > 0 else "0%"
        for c, v in enumerate([cargo_labels.get(ck, ck), cv, pct, ""], 1):
            _style_cell(ws, r, c, v)

    _auto_width(ws)
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 16
    ws.column_dimensions["D"].width = 12

    output = BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f"运营汇总_{year}年{month}月.xlsx"
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# ====== 预览 ======
@router.get("/reports/preview", summary="预览报表数据（JSON）")
def preview_report(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    cargo_type: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """预览订单数据，不下载文件"""
    q = db.query(Shipment)
    if current_user.role == "shipper":
        q = q.filter(Shipment.shipper_id == current_user.id)
    elif current_user.role == "carrier":
        q = q.filter(Shipment.carrier_id == current_user.id)

    if status:
        q = q.filter(Shipment.status == status)
    if start_date:
        try:
            q = q.filter(Shipment.created_at >= datetime.strptime(start_date, "%Y-%m-%d"))
        except ValueError:
            pass
    if end_date:
        try:
            q = q.filter(Shipment.created_at <= datetime.strptime(end_date, "%Y-%m-%d"))
        except ValueError:
            pass

    shipments = q.order_by(Shipment.created_at.desc()).limit(limit).all()

    rows = []
    status_map = {
        "pending": "待发运", "in_transit": "运输中", "delivered": "已送达",
        "completed": "已完成", "cancelled": "已取消",
    }
    total_weight = 0.0
    total_cost = 0.0
    for s in shipments:
        cargo = s.get_cargo_info()
        route = s.get_route_info()
        weight = (cargo.get("weight_ton", 0) or 0) if isinstance(cargo, dict) else 0
        total_weight += weight
        total_cost += (s.total_cost or 0)
        rows.append({
            "shipment_no": s.shipment_no,
            "shipper_name": s.shipper.company_name if s.shipper else "",
            "carrier_name": s.carrier.company_name if s.carrier else "",
            "origin": route.get("origin_city", "") if isinstance(route, dict) else "",
            "dest": route.get("dest_city", "") if isinstance(route, dict) else "",
            "cargo_name": cargo.get("cargo_name", "") if isinstance(cargo, dict) else "",
            "cargo_type": cargo.get("cargo_type", "") if isinstance(cargo, dict) else "",
            "weight_ton": weight,
            "total_cost": s.total_cost or 0,
            "status": status_map.get(s.status, s.status),
            "created_at": s.created_at.isoformat() if s.created_at else "",
        })

    return {
        "total_records": q.count(),
        "preview_count": len(rows),
        "total_weight": round(total_weight, 2),
        "total_cost": round(total_cost, 2),
        "rows": rows,
    }
