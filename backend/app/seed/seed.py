"""数据库种子数据填充 — 湖南省多式联运网络 + 演示账号"""
import random
from datetime import datetime, timedelta
from app.database import SessionLocal
from app.models.network import Node, Arc
from app.models.transport import TransportMode, EmissionFactor
from app.models.cargo import CargoCategory
from app.models.user import User
from app.models.route_template import RouteTemplate
from app.utils.auth import get_password_hash

# ============================================================
# 节点数据: 16个关键节点 (对应论文表2-5)
# ============================================================
NODES_DATA = [
    ("N01", "郴州产业园", "郴州市", "origin", "smelter",
     25.7705, 113.0146, 500, 0, 800, 0, 2.5, 0, 0, 150, 0),
    ("N02", "衡阳松木港", "衡阳市", "transshipment", "port",
     26.8932, 112.5720, 400, 300, 600, 4.0, 3.0, 3.5, 280, 180, 200),
    ("N03", "株洲北站(铁路枢纽)", "株洲市", "transshipment", "rail_yard",
     27.8333, 113.1333, 800, 0, 500, 0, 2.0, 0, 0, 120, 0),
    ("N04", "株洲港", "株洲市", "transshipment", "port",
     27.8500, 113.0800, 200, 400, 400, 5.0, 3.5, 4.0, 300, 200, 220),
    ("N05", "湘潭港", "湘潭市", "transshipment", "port",
     27.8500, 112.9500, 300, 500, 500, 4.5, 3.0, 3.5, 260, 170, 190),
    ("N06", "湘潭九华物流园", "湘潭市", "transshipment", "warehouse",
     27.9000, 112.9200, 300, 0, 600, 0, 2.5, 0, 0, 140, 0),
    ("N07", "长沙霞凝港", "长沙市", "transshipment", "port",
     28.3000, 112.9500, 500, 600, 700, 4.0, 2.5, 3.0, 250, 160, 180),
    ("N08", "长沙北站(铁路枢纽)", "长沙市", "transshipment", "rail_yard",
     28.2500, 113.0000, 900, 0, 600, 0, 2.0, 0, 0, 130, 0),
    ("N09", "长沙新港", "长沙市", "transshipment", "port",
     28.3200, 112.9200, 300, 500, 500, 4.5, 3.0, 3.5, 270, 180, 200),
    ("N10", "岳阳城陵矶港", "岳阳市", "transshipment", "port",
     29.4500, 113.1500, 600, 1200, 800, 3.5, 2.5, 3.0, 220, 150, 170),
    ("N11", "岳阳临港物流园", "岳阳市", "transshipment", "warehouse",
     29.4200, 113.1800, 400, 500, 600, 3.0, 2.0, 2.5, 200, 130, 150),
    ("N12", "武汉阳逻港", "武汉市", "transshipment", "port",
     30.6200, 114.5500, 600, 1500, 800, 3.5, 2.5, 3.0, 220, 150, 170),
    ("N13", "九江港", "九江市", "transshipment", "port",
     29.7300, 115.9800, 300, 800, 400, 4.0, 3.0, 3.5, 240, 170, 190),
    ("N14", "芜湖港", "芜湖市", "transshipment", "port",
     31.3500, 118.3700, 400, 1000, 500, 3.5, 2.5, 3.0, 230, 160, 180),
    ("N15", "南京龙潭港", "南京市", "transshipment", "port",
     32.1600, 119.0200, 500, 1200, 600, 3.0, 2.0, 2.5, 200, 140, 160),
    ("N16", "上海洋山港", "上海市", "destination", "port",
     30.6200, 122.0700, 800, 2000, 1000, 3.0, 2.0, 2.5, 200, 140, 160),
    # ===== 新增湖南省内节点 (N17-N22) =====
    ("N17", "常德港(沅江枢纽)", "常德市", "transshipment", "port",
     29.0300, 111.6800, 200, 500, 400, 4.0, 3.0, 3.0, 250, 170, 180),
    ("N18", "益阳港(资江枢纽)", "益阳市", "transshipment", "port",
     28.5800, 112.3500, 150, 400, 350, 4.5, 3.5, 3.5, 260, 180, 190),
    ("N19", "娄底产业园(钢铁基地)", "娄底市", "origin", "smelter",
     27.7300, 111.9900, 600, 0, 500, 0, 2.5, 0, 0, 140, 0),
    ("N20", "怀化铁路枢纽", "怀化市", "transshipment", "rail_yard",
     27.5500, 109.9700, 800, 0, 400, 0, 2.0, 0, 0, 110, 0),
    ("N21", "永州产业园(对接广西)", "永州市", "origin", "smelter",
     26.4200, 111.6100, 300, 200, 500, 5.0, 3.0, 4.0, 280, 190, 210),
    ("N22", "邵阳产业园", "邵阳市", "origin", "smelter",
     27.2400, 111.4700, 300, 0, 400, 0, 2.5, 0, 0, 150, 0),
]

# ============================================================
# 弧段数据: 公路/铁路/水运
# ============================================================
ARCS_DATA = [
    # ===== 公路 (road) =====
    (1, 2, "road", 150, 2.5, 1800, 120, 60, 0.062),
    (2, 3, "road", 130, 2.2, 1600, 105, 60, 0.062),
    (2, 4, "road", 140, 2.3, 1700, 110, 60, 0.062),
    (3, 4, "road", 30, 0.5, 500, 35, 60, 0.062),
    (3, 5, "road", 55, 0.9, 800, 55, 60, 0.062),
    (3, 6, "road", 40, 0.7, 600, 40, 60, 0.062),
    (4, 5, "road", 40, 0.7, 600, 40, 60, 0.062),
    (5, 6, "road", 20, 0.4, 350, 25, 60, 0.062),
    (5, 7, "road", 50, 0.8, 750, 50, 60, 0.062),
    (6, 7, "road", 45, 0.8, 700, 45, 60, 0.062),
    (6, 8, "road", 35, 0.6, 550, 38, 60, 0.062),
    (7, 8, "road", 25, 0.5, 400, 28, 60, 0.062),
    (7, 9, "road", 20, 0.4, 350, 25, 60, 0.062),
    (7, 10, "road", 160, 2.7, 2000, 130, 60, 0.062),
    (8, 10, "road", 155, 2.6, 1900, 125, 60, 0.062),
    (9, 10, "road", 145, 2.4, 1800, 120, 60, 0.062),
    (9, 11, "road", 30, 0.5, 500, 35, 60, 0.062),
    (10, 11, "road", 20, 0.4, 350, 25, 60, 0.062),
    (10, 12, "road", 230, 3.8, 2800, 180, 60, 0.062),
    (11, 12, "road", 225, 3.7, 2700, 175, 60, 0.062),
    (12, 13, "road", 250, 4.2, 3000, 195, 60, 0.062),
    (13, 14, "road", 350, 5.8, 4200, 270, 60, 0.062),
    (14, 15, "road", 110, 1.8, 1400, 90, 60, 0.062),
    (15, 16, "road", 310, 5.2, 3700, 240, 60, 0.062),
    # ===== 铁路 (rail) =====
    (1, 3, "rail", 280, 3.5, 2200, 100, 80, 0.022),
    (2, 3, "rail", 125, 1.6, 1000, 48, 80, 0.022),
    (3, 6, "rail", 35, 0.5, 350, 18, 70, 0.022),
    (3, 7, "rail", 90, 1.2, 750, 38, 75, 0.022),
    (6, 8, "rail", 30, 0.4, 300, 15, 70, 0.022),
    (7, 8, "rail", 20, 0.3, 250, 12, 70, 0.022),
    (8, 10, "rail", 150, 1.9, 1200, 60, 80, 0.022),
    (10, 12, "rail", 220, 2.8, 1700, 85, 80, 0.022),
    (12, 13, "rail", 240, 3.0, 1850, 90, 80, 0.022),
    (13, 14, "rail", 340, 4.3, 2600, 130, 80, 0.022),
    (14, 15, "rail", 100, 1.3, 800, 40, 80, 0.022),
    (15, 16, "rail", 300, 3.8, 2300, 115, 80, 0.022),
    # ===== 水运 (waterway) =====
    (2, 4, "waterway", 135, 6.8, 800, 40, 20, 0.008),
    (2, 5, "waterway", 155, 7.8, 900, 45, 20, 0.008),
    (4, 5, "waterway", 35, 1.8, 250, 12, 20, 0.008),
    (4, 7, "waterway", 95, 4.8, 600, 30, 20, 0.008),
    (5, 7, "waterway", 45, 2.3, 300, 15, 20, 0.008),
    (5, 9, "waterway", 50, 2.5, 350, 18, 20, 0.008),
    (7, 9, "waterway", 15, 0.8, 150, 8, 20, 0.008),
    (7, 10, "waterway", 155, 7.8, 900, 45, 20, 0.008),
    (9, 10, "waterway", 140, 7.0, 850, 42, 20, 0.008),
    (9, 11, "waterway", 25, 1.3, 200, 10, 20, 0.008),
    (10, 11, "waterway", 15, 0.8, 150, 8, 20, 0.008),
    (10, 12, "waterway", 225, 11.3, 1200, 60, 20, 0.008),
    (11, 12, "waterway", 220, 11.0, 1150, 58, 20, 0.008),
    (12, 13, "waterway", 245, 12.3, 1300, 65, 20, 0.008),
    (13, 14, "waterway", 345, 17.3, 1800, 90, 20, 0.008),
    (14, 15, "waterway", 105, 5.3, 600, 30, 20, 0.008),
    (15, 16, "waterway", 305, 15.3, 1600, 80, 20, 0.008),
    # ===== 新增弧段: 常德/益阳/娄底/怀化/永州/邵阳 =====
    # 常德 (N17) — 沅江→洞庭湖方向
    (17, 18, "waterway", 85, 4.3, 500, 25, 20, 0.008),
    (17, 18, "road", 95, 1.6, 1200, 80, 60, 0.062),
    (17, 10, "waterway", 170, 8.5, 1000, 50, 20, 0.008),
    (17, 10, "road", 185, 3.0, 2300, 145, 60, 0.062),
    (17, 8, "rail", 175, 2.2, 1400, 70, 80, 0.022),
    (17, 7, "road", 170, 2.8, 2100, 135, 60, 0.062),
    # 益阳 (N18) — 资江→长沙/岳阳
    (18, 7, "waterway", 80, 4.0, 480, 25, 20, 0.008),
    (18, 7, "road", 75, 1.3, 950, 60, 60, 0.062),
    (18, 10, "waterway", 130, 6.5, 800, 40, 20, 0.008),
    (18, 9, "road", 70, 1.2, 900, 55, 60, 0.062),
    # 娄底 (N19) — 钢铁基地→湘潭/株洲/邵阳
    (19, 6, "road", 120, 2.0, 1500, 95, 60, 0.062),
    (19, 3, "rail", 150, 1.9, 1200, 60, 80, 0.022),
    (19, 5, "road", 115, 1.9, 1450, 90, 60, 0.062),
    (19, 3, "road", 160, 2.7, 2000, 125, 60, 0.062),
    (19, 22, "rail", 100, 1.3, 800, 40, 80, 0.022),
    # 怀化 (N20) — 湘西铁路枢纽→娄底/邵阳
    (20, 19, "rail", 230, 2.9, 1800, 90, 80, 0.022),
    (20, 19, "road", 250, 4.2, 3100, 195, 60, 0.062),
    (20, 22, "road", 200, 3.3, 2500, 155, 60, 0.062),
    # 永州 (N21) — 湘南门户→衡阳/邵阳/郴州
    (21, 2, "road", 140, 2.3, 1750, 110, 60, 0.062),
    (21, 2, "rail", 135, 1.7, 1100, 55, 80, 0.022),
    (21, 22, "road", 120, 2.0, 1500, 95, 60, 0.062),
    (21, 1, "rail", 180, 2.3, 1400, 70, 80, 0.022),
    # 邵阳 (N22) — 湘中工业→衡阳/湘潭
    (22, 2, "road", 135, 2.2, 1700, 105, 60, 0.062),
    (22, 2, "rail", 130, 1.6, 1050, 50, 80, 0.022),
    (22, 6, "road", 150, 2.5, 1850, 115, 60, 0.062),
]

# ============================================================
# 预置路径模板
# ============================================================
ROUTE_TEMPLATES_DATA = [
    {
        "name": "郴州→上海（铁水联运-快线）",
        "origin_node_id": 1, "dest_node_id": 16,
        "origin_city": "郴州市", "dest_city": "上海市",
        "cargo_types": '["general", "nonferrous", "machinery"]',
        "path_nodes": "[1, 3, 7, 10, 12, 13, 14, 15, 16]",
        "mode_sequence": '["rail", "rail", "waterway", "waterway", "waterway", "waterway", "waterway", "waterway"]',
        "typical_cost": 185, "typical_time": 72, "transship_count": 1,
        "schedule_note": "株洲北站每日发车，长沙霞凝港周二/四/六发船",
    },
    {
        "name": "郴州→上海（公水联运-经济型）",
        "origin_node_id": 1, "dest_node_id": 16,
        "origin_city": "郴州市", "dest_city": "上海市",
        "cargo_types": '["general", "nonferrous"]',
        "path_nodes": "[1, 2, 5, 7, 10, 12, 13, 14, 15, 16]",
        "mode_sequence": '["road", "waterway", "waterway", "waterway", "waterway", "waterway", "waterway", "waterway", "waterway"]',
        "typical_cost": 210, "typical_time": 96, "transship_count": 1,
        "schedule_note": "衡阳松木港周一/三/五发船，岳阳城陵矶港每日发船",
    },
    {
        "name": "岳阳→武汉（水运直达）",
        "origin_node_id": 10, "dest_node_id": 12,
        "origin_city": "岳阳市", "dest_city": "武汉市",
        "cargo_types": '["general", "nonferrous", "machinery"]',
        "path_nodes": "[10, 12]",
        "mode_sequence": '["waterway"]',
        "typical_cost": 60, "typical_time": 12, "transship_count": 0,
        "schedule_note": "岳阳城陵矶港每日发船，约12小时到达武汉阳逻港",
    },
    {
        "name": "长沙→南京（铁路直达）",
        "origin_node_id": 8, "dest_node_id": 15,
        "origin_city": "长沙市", "dest_city": "南京市",
        "cargo_types": '["general", "nonferrous", "machinery"]',
        "path_nodes": "[8, 10, 12, 13, 14, 15]",
        "mode_sequence": '["rail", "rail", "rail", "rail", "rail"]',
        "typical_cost": 130, "typical_time": 16, "transship_count": 0,
        "schedule_note": "长沙北站每日2班货运列车，经岳阳/武汉/九江/芜湖直达南京",
    },
    {
        "name": "株洲→上海（铁水联运-经岳阳）",
        "origin_node_id": 3, "dest_node_id": 16,
        "origin_city": "株洲市", "dest_city": "上海市",
        "cargo_types": '["general", "nonferrous", "machinery"]',
        "path_nodes": "[3, 8, 10, 12, 13, 14, 15, 16]",
        "mode_sequence": '["rail", "rail", "waterway", "waterway", "waterway", "waterway", "waterway"]',
        "typical_cost": 160, "typical_time": 60, "transship_count": 1,
        "schedule_note": "株洲北站→长沙北站铁路每日发车，岳阳港周二/四/六发船",
    },
    {
        "name": "怀化→上海（铁铁水联运）",
        "origin_node_id": 20, "dest_node_id": 16,
        "origin_city": "怀化市", "dest_city": "上海市",
        "cargo_types": '["general", "nonferrous", "machinery"]',
        "path_nodes": "[20, 19, 3, 8, 10, 12, 13, 14, 15, 16]",
        "mode_sequence": '["rail", "rail", "rail", "rail", "waterway", "waterway", "waterway", "waterway", "waterway"]',
        "typical_cost": 240, "typical_time": 82, "transship_count": 1,
        "schedule_note": "怀化→娄底→株洲铁路每日发车，岳阳城陵矶港周二/四/六发船",
    },
    {
        "name": "常德→上海（水水联运-经洞庭湖）",
        "origin_node_id": 17, "dest_node_id": 16,
        "origin_city": "常德市", "dest_city": "上海市",
        "cargo_types": '["general", "nonferrous"]',
        "path_nodes": "[17, 10, 12, 13, 14, 15, 16]",
        "mode_sequence": '["waterway", "waterway", "waterway", "waterway", "waterway", "waterway"]',
        "typical_cost": 130, "typical_time": 60, "transship_count": 1,
        "schedule_note": "常德港周一/三/五发船，经洞庭湖至岳阳换装长江船",
    },
    {
        "name": "永州→上海（铁水联运-经衡阳）",
        "origin_node_id": 21, "dest_node_id": 16,
        "origin_city": "永州市", "dest_city": "上海市",
        "cargo_types": '["general", "nonferrous", "machinery"]',
        "path_nodes": "[21, 2, 4, 7, 10, 12, 13, 14, 15, 16]",
        "mode_sequence": '["rail", "waterway", "waterway", "waterway", "waterway", "waterway", "waterway", "waterway", "waterway"]',
        "typical_cost": 200, "typical_time": 88, "transship_count": 1,
        "schedule_note": "永州→衡阳铁路每日2班，衡阳松木港周一/三/五发船",
    },
]


def run_seed():
    """填充种子数据（幂等：已存在则跳过）"""
    db = SessionLocal()
    try:
        # === 节点 ===
        if db.query(Node).count() == 0:
            print("📌 填充节点数据 (N01-N22)...")
            for n in NODES_DATA:
                node = Node(
                    code=n[0], name=n[1], city=n[2], node_type=n[3],
                    facility_type=n[4], lat=n[5], lng=n[6],
                    capacity_rail=n[7], capacity_water=n[8], capacity_road=n[9],
                    transship_time_rw=n[10], transship_time_rr=n[11], transship_time_ww=n[12],
                    transship_cost_rw=n[13], transship_cost_rr=n[14], transship_cost_ww=n[15],
                )
                db.add(node)
            db.commit()
            print("  ✅ 22个节点已填充")

        # === 弧段 ===
        if db.query(Arc).count() == 0:
            print("📌 填充网络弧段数据...")
            for a in ARCS_DATA:
                arc = Arc(
                    from_node_id=a[0], to_node_id=a[1],
                    transport_mode=a[2], distance_km=a[3],
                    transit_time_h=a[4], cost_per_teu=a[5],
                    cost_per_ton=a[6], speed_kmh=a[7],
                    carbon_factor=a[8],
                )
                db.add(arc)
            db.commit()
            print(f"  ✅ {len(ARCS_DATA)}条弧段已填充")

        # === 运输方式 ===
        if db.query(TransportMode).count() == 0:
            print("📌 填充运输方式参数...")
            modes = [
                TransportMode(mode_code="road", mode_name="公路运输",
                              base_cost_per_km_ton=0.85, avg_speed_kmh=60,
                              damage_rate_per_mil=0.015, carbon_factor_kg=0.062,
                              capacity_per_unit=25, reliability=0.92),
                TransportMode(mode_code="rail", mode_name="铁路运输",
                              base_cost_per_km_ton=0.38, avg_speed_kmh=75,
                              damage_rate_per_mil=0.005, carbon_factor_kg=0.022,
                              capacity_per_unit=100, reliability=0.97),
                TransportMode(mode_code="waterway", mode_name="水路运输",
                              base_cost_per_km_ton=0.15, avg_speed_kmh=20,
                              damage_rate_per_mil=0.002, carbon_factor_kg=0.008,
                              capacity_per_unit=500, reliability=0.90),
            ]
            db.add_all(modes)
            db.commit()
            print("  ✅ 运输方式参数已填充")

        # === 货物品类（扩展为三大类） ===
        if db.query(CargoCategory).count() == 0:
            print("📌 填充货物品类...")
            categories = [
                CargoCategory(name="普通大宗（煤炭/矿石）", category_code="GENERAL_BULK",
                              default_value_per_ton=800, damage_tolerance=0.02,
                              compatible_modes="R,T,W", is_hazardous=False),
                CargoCategory(name="有色金属（铜/锌/铅）", category_code="NONFERROUS",
                              default_value_per_ton=22000, damage_tolerance=0.008,
                              compatible_modes="R,T,W", is_hazardous=False),
                CargoCategory(name="大型机械（工程机械）", category_code="MACHINERY",
                              default_value_per_ton=50000, damage_tolerance=0.003,
                              compatible_modes="R,T,W", is_hazardous=False),
                CargoCategory(name="精密加工件", category_code="PRECISION",
                              default_value_per_ton=120000, damage_tolerance=0.003,
                              compatible_modes="R,T", is_hazardous=False),
            ]
            db.add_all(categories)
            db.commit()
            print("  ✅ 4个货物品类已填充")

        # === 碳排放因子 ===
        if db.query(EmissionFactor).count() == 0:
            print("📌 填充碳排放因子...")
            factors = [
                EmissionFactor(mode_code="road", fuel_type="diesel",
                               co2_per_ton_km=0.062, energy_mj_per_ton_km=0.85,
                               cbam_eur_per_ton_co2=85.0),
                EmissionFactor(mode_code="rail", fuel_type="electric",
                               co2_per_ton_km=0.022, energy_mj_per_ton_km=0.30,
                               cbam_eur_per_ton_co2=85.0),
                EmissionFactor(mode_code="waterway", fuel_type="heavy_fuel_oil",
                               co2_per_ton_km=0.008, energy_mj_per_ton_km=0.12,
                               cbam_eur_per_ton_co2=85.0),
            ]
            db.add_all(factors)
            db.commit()
            print("  ✅ 碳排放因子已填充")

        # === 默认用户（4种角色） ===
        if db.query(User).count() == 0:
            print("📌 创建默认用户（4种角色）...")
            default_users = [
                User(username="admin", email="admin@logistics.com",
                     hashed_password=get_password_hash("admin123"), role="admin",
                     company_name="平台管理", phone="13800000000"),
                User(username="shipper", email="shipper@logistics.com",
                     hashed_password=get_password_hash("shipper123"), role="shipper",
                     company_name="湖南有色物流有限公司", phone="13800000001",
                     credit_code="91430100MA4L123456"),
                User(username="carrier", email="carrier@logistics.com",
                     hashed_password=get_password_hash("carrier123"), role="carrier",
                     company_name="长沙联运物流有限公司", phone="13800000002",
                     credit_code="91430100MA4L654321"),
                User(username="receiver", email="receiver@logistics.com",
                     hashed_password=get_password_hash("receiver123"), role="receiver",
                     company_name="上海宝钢收货部", phone="13800000003"),
            ]
            db.add_all(default_users)
            db.commit()
            print("  ✅ 管理员 admin/admin123 已创建")
            print("  ✅ 托运人 shipper/shipper123 已创建")
            print("  ✅ 承运人 carrier/carrier123 已创建")
            print("  ✅ 收货人 receiver/receiver123 已创建")

        # === 预置路径模板 ===
        if db.query(RouteTemplate).count() == 0:
            print("📌 填充预置路径模板...")
            for t in ROUTE_TEMPLATES_DATA:
                template = RouteTemplate(**t)
                db.add(template)
            db.commit()
            print(f"  ✅ {len(ROUTE_TEMPLATES_DATA)}条预置路径模板已填充")

        print("🎉 数据库种子数据填充完毕!")

    except Exception as e:
        db.rollback()
        print(f"⚠️ 种子数据填充出错: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
