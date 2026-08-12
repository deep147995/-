"""数据库种子数据填充 — 湖南省联运网络完整初始化数据"""
import random
from app.database import SessionLocal
from app.models.network import Node, Arc
from app.models.transport import TransportMode, EmissionFactor
from app.models.cargo import CargoCategory
from app.models.monitoring import CapacitySnapshot
from app.models.user import User
from app.utils.auth import get_password_hash

# ============================================================
# 节点数据: 16个关键节点 (对应论文表2-5)
# 覆盖: 郴州→衡阳→株洲→湘潭→长沙→岳阳→(长江)→武汉→九江→芜湖→南京→上海
# ============================================================
NODES_DATA = [
    # (code, name, city, node_type, facility_type, lat, lng,
    #  cap_rail, cap_water, cap_road,
    #  ts_time_rw, ts_time_rr, ts_time_ww,
    #  ts_cost_rw, ts_cost_rr, ts_cost_ww)
    ("N01", "郴州有色金属产业园", "郴州市", "origin", "smelter",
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
]

# ============================================================
# 弧段数据: 公路/铁路/水运 (对应表4-4算例网络弧段)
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
    # ===== 水运 (waterway) — 湘江+长江 =====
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
]


def run_seed():
    """填充种子数据（幂等：已存在则跳过）"""
    db = SessionLocal()
    try:
        # === 节点 ===
        if db.query(Node).count() == 0:
            print("📌 填充节点数据 (N01-N16)...")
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
            print("  ✅ 16个节点已填充")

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

        # === 运输方式参数 (表4-5) ===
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

        # === 货物品类 ===
        if db.query(CargoCategory).count() == 0:
            print("📌 填充货物品类...")
            categories = [
                CargoCategory(name="锌锭", category_code="ZINC_INGOT",
                              default_value_per_ton=22000, damage_tolerance=0.008,
                              compatible_modes="R,T,W", is_hazardous=False),
                CargoCategory(name="铜材", category_code="COPPER",
                              default_value_per_ton=68000, damage_tolerance=0.005,
                              compatible_modes="R,T,W", is_hazardous=False),
                CargoCategory(name="铅锭", category_code="LEAD_INGOT",
                              default_value_per_ton=18000, damage_tolerance=0.010,
                              compatible_modes="R,T,W", is_hazardous=True),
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

        # === 默认用户 ===
        if db.query(User).count() == 0:
            print("📌 创建默认用户...")
            default_users = [
                User(username="admin", email="admin@xiangtong.com",
                     hashed_password=get_password_hash("admin123"), role="admin"),
                User(username="demo", email="demo@xiangtong.com",
                     hashed_password=get_password_hash("demo123"), role="user"),
                User(username="test", email="test@xiangtong.com",
                     hashed_password=get_password_hash("test123"), role="user"),
            ]
            db.add_all(default_users)
            db.commit()
            print("  ✅ 管理员 admin/admin123 已创建")
            print("  ✅ 演示账号 demo/demo123 已创建")
            print("  ✅ 测试账号 test/test123 已创建")

        # === 运力快照 (模拟数据) ===
        if db.query(CapacitySnapshot).count() == 0:
            print("📌 生成运力快照...")
            nodes = db.query(Node).all()
            for node in nodes:
                for mode, cap in [("road", node.capacity_road), ("rail", node.capacity_rail), ("waterway", node.capacity_water)]:
                    if cap > 0:
                        snap = CapacitySnapshot(
                            node_id=node.id, mode=mode,
                            used_capacity=round(random.uniform(0.2, 0.7) * cap, 2),
                            total_capacity=cap,
                        )
                        db.add(snap)
            db.commit()
            print("  ✅ 运力快照已生成")

        print("🎉 数据库种子数据填充完毕!")

    except Exception as e:
        db.rollback()
        print(f"⚠️ 种子数据填充出错: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
