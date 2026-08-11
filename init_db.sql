-- ============================================================
-- 有色金属多式联运智能决策与调度平台
-- 数据库初始化脚本 (PostgreSQL)
-- 包含: 湖南省16个关键节点 + 网络弧段 + 运输方式参数 + 货物品类
-- 数据来源: 论文 表2-5, 表4-4, 表4-5
-- ============================================================

-- 1. 节点表 (湖南省16个关键节点, 对应表2-5)
CREATE TABLE IF NOT EXISTS nodes (
    id SERIAL PRIMARY KEY,
    code VARCHAR(10) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    city VARCHAR(50) NOT NULL,
    node_type VARCHAR(20) NOT NULL CHECK (node_type IN ('origin', 'transshipment', 'destination')),
    facility_type VARCHAR(30) DEFAULT 'warehouse',
    lat DECIMAL(10,6) NOT NULL,
    lng DECIMAL(10,6) NOT NULL,
    capacity_rail DECIMAL(12,2) DEFAULT 0,
    capacity_water DECIMAL(12,2) DEFAULT 0,
    capacity_road DECIMAL(12,2) DEFAULT 0,
    transship_time_rw DECIMAL(6,2) DEFAULT 0,   -- 铁↔水换装标准时间(h)
    transship_time_rr DECIMAL(6,2) DEFAULT 0,   -- 公↔铁换装标准时间(h)
    transship_time_ww DECIMAL(6,2) DEFAULT 0,   -- 公↔水换装标准时间(h)
    transship_cost_rw DECIMAL(10,2) DEFAULT 0,  -- 铁↔水换装费用(元/TEU)
    transship_cost_rr DECIMAL(10,2) DEFAULT 0,  -- 公↔铁换装费用
    transship_cost_ww DECIMAL(10,2) DEFAULT 0,  -- 公↔水换装费用
    current_queue_h DECIMAL(6,2) DEFAULT 0,
    status VARCHAR(20) DEFAULT 'normal' CHECK (status IN ('normal', 'busy', 'congested')),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- N01-N16: 郴州→衡阳→株洲→湘潭→长沙→岳阳→(长江水运)→武汉→九江→芜湖→南京→上海
-- 覆盖湘南矿产产区到华东消费/出口市场的完整走廊
INSERT INTO nodes (code, name, city, node_type, facility_type, lat, lng,
    capacity_rail, capacity_water, capacity_road,
    transship_time_rw, transship_time_rr, transship_time_ww,
    transship_cost_rw, transship_cost_rr, transship_cost_ww) VALUES
('N01', '郴州有色金属产业园', '郴州市', 'origin', 'smelter',        25.7705, 113.0146, 500, 0,   800, 0,  2.5, 0,   0,   150, 0),
('N02', '衡阳松木港',         '衡阳市', 'transshipment', 'port',    26.8932, 112.5720, 400, 300, 600, 4.0, 3.0, 3.5, 280, 180, 200),
('N03', '株洲北站(铁路枢纽)', '株洲市', 'transshipment', 'rail_yard',27.8333, 113.1333, 800, 0,   500, 0,   2.0, 0,   0,   120, 0),
('N04', '株洲港',             '株洲市', 'transshipment', 'port',    27.8500, 113.0800, 200, 400, 400, 5.0, 3.5, 4.0, 300, 200, 220),
('N05', '湘潭港',             '湘潭市', 'transshipment', 'port',    27.8500, 112.9500, 300, 500, 500, 4.5, 3.0, 3.5, 260, 170, 190),
('N06', '湘潭九华物流园',     '湘潭市', 'transshipment', 'warehouse',27.9000, 112.9200, 300, 0,   600, 0,   2.5, 0,   0,   140, 0),
('N07', '长沙霞凝港',         '长沙市', 'transshipment', 'port',    28.3000, 112.9500, 500, 600, 700, 4.0, 2.5, 3.0, 250, 160, 180),
('N08', '长沙北站(铁路枢纽)', '长沙市', 'transshipment', 'rail_yard',28.2500, 113.0000, 900, 0,   600, 0,   2.0, 0,   0,   130, 0),
('N09', '长沙新港',           '长沙市', 'transshipment', 'port',    28.3200, 112.9200, 300, 500, 500, 4.5, 3.0, 3.5, 270, 180, 200),
('N10', '岳阳城陵矶港',       '岳阳市', 'transshipment', 'port',    29.4500, 113.1500, 600, 1200,800, 3.5, 2.5, 3.0, 220, 150, 170),
('N11', '岳阳临港物流园',     '岳阳市', 'transshipment', 'warehouse',29.4200, 113.1800, 400, 500, 600, 3.0, 2.0, 2.5, 200, 130, 150),
('N12', '武汉阳逻港',         '武汉市', 'transshipment', 'port',    30.6200, 114.5500, 600, 1500,800, 3.5, 2.5, 3.0, 220, 150, 170),
('N13', '九江港',             '九江市', 'transshipment', 'port',    29.7300, 115.9800, 300, 800, 400, 4.0, 3.0, 3.5, 240, 170, 190),
('N14', '芜湖港',             '芜湖市', 'transshipment', 'port',    31.3500, 118.3700, 400, 1000,500, 3.5, 2.5, 3.0, 230, 160, 180),
('N15', '南京龙潭港',         '南京市', 'transshipment', 'port',    32.1600, 119.0200, 500, 1200,600, 3.0, 2.0, 2.5, 200, 140, 160),
('N16', '上海洋山港',         '上海市', 'destination',  'port',     30.6200, 122.0700, 800, 2000,1000,3.0, 2.0, 2.5, 200, 140, 160)
ON CONFLICT (code) DO NOTHING;

-- 2. 弧段表 (网络边, 对应表4-4算例网络弧段)
CREATE TABLE IF NOT EXISTS arcs (
    id SERIAL PRIMARY KEY,
    from_node_id INTEGER NOT NULL REFERENCES nodes(id),
    to_node_id INTEGER NOT NULL REFERENCES nodes(id),
    transport_mode VARCHAR(10) NOT NULL CHECK (transport_mode IN ('road', 'rail', 'waterway')),
    distance_km DECIMAL(10,2) NOT NULL,
    transit_time_h DECIMAL(8,2) NOT NULL,
    cost_per_teu DECIMAL(10,2) NOT NULL,
    cost_per_ton DECIMAL(10,2) NOT NULL,
    speed_kmh DECIMAL(8,2) NOT NULL,
    carbon_factor DECIMAL(10,4) NOT NULL DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    UNIQUE(from_node_id, to_node_id, transport_mode)
);

-- 插入弧段数据: 覆盖公路、铁路、水运三种方式
-- 公路弧段 (road)
INSERT INTO arcs (from_node_id, to_node_id, transport_mode, distance_km, transit_time_h, cost_per_teu, cost_per_ton, speed_kmh, carbon_factor) VALUES
-- 湖南省内公路连接
(1, 2, 'road',  150, 2.5,  1800, 120, 60, 0.062),
(2, 3, 'road',  130, 2.2,  1600, 105, 60, 0.062),
(2, 4, 'road',  140, 2.3,  1700, 110, 60, 0.062),
(3, 4, 'road',   30, 0.5,   500,  35, 60, 0.062),
(3, 5, 'road',   55, 0.9,   800,  55, 60, 0.062),
(3, 6, 'road',   40, 0.7,   600,  40, 60, 0.062),
(4, 5, 'road',   40, 0.7,   600,  40, 60, 0.062),
(5, 6, 'road',   20, 0.4,   350,  25, 60, 0.062),
(5, 7, 'road',   50, 0.8,   750,  50, 60, 0.062),
(6, 7, 'road',   45, 0.8,   700,  45, 60, 0.062),
(6, 8, 'road',   35, 0.6,   550,  38, 60, 0.062),
(7, 8, 'road',   25, 0.5,   400,  28, 60, 0.062),
(7, 9, 'road',   20, 0.4,   350,  25, 60, 0.062),
(7, 10,'road',  160, 2.7,  2000, 130, 60, 0.062),
(8, 10,'road',  155, 2.6,  1900, 125, 60, 0.062),
(9, 10,'road',  145, 2.4,  1800, 120, 60, 0.062),
(9, 11,'road',   30, 0.5,   500,  35, 60, 0.062),
(10,11,'road',   20, 0.4,   350,  25, 60, 0.062),
-- 长江走廊公路连接
(10,12,'road',  230, 3.8,  2800, 180, 60, 0.062),
(11,12,'road',  225, 3.7,  2700, 175, 60, 0.062),
(12,13,'road',  250, 4.2,  3000, 195, 60, 0.062),
(13,14,'road',  350, 5.8,  4200, 270, 60, 0.062),
(14,15,'road',  110, 1.8,  1400,  90, 60, 0.062),
(15,16,'road',  310, 5.2,  3700, 240, 60, 0.062)
ON CONFLICT (from_node_id, to_node_id, transport_mode) DO NOTHING;

-- 铁路弧段 (rail)
INSERT INTO arcs (from_node_id, to_node_id, transport_mode, distance_km, transit_time_h, cost_per_teu, cost_per_ton, speed_kmh, carbon_factor) VALUES
(1, 3, 'rail',  280, 3.5,  2200, 100, 80, 0.022),
(2, 3, 'rail',  125, 1.6,  1000,  48, 80, 0.022),
(3, 6, 'rail',   35, 0.5,   350,  18, 70, 0.022),
(3, 7, 'rail',   90, 1.2,   750,  38, 75, 0.022),
(6, 8, 'rail',   30, 0.4,   300,  15, 70, 0.022),
(7, 8, 'rail',   20, 0.3,   250,  12, 70, 0.022),
(8, 10,'rail',  150, 1.9,  1200,  60, 80, 0.022),
(10,12,'rail',  220, 2.8,  1700,  85, 80, 0.022),
(12,13,'rail',  240, 3.0,  1850,  90, 80, 0.022),
(13,14,'rail',  340, 4.3,  2600, 130, 80, 0.022),
(14,15,'rail',  100, 1.3,   800,  40, 80, 0.022),
(15,16,'rail',  300, 3.8,  2300, 115, 80, 0.022)
ON CONFLICT (from_node_id, to_node_id, transport_mode) DO NOTHING;

-- 水运弧段 (waterway) — 湘江+长江黄金水道
INSERT INTO arcs (from_node_id, to_node_id, transport_mode, distance_km, transit_time_h, cost_per_teu, cost_per_ton, speed_kmh, carbon_factor) VALUES
-- 湘江水运
(2, 4, 'waterway',  135, 6.8,   800,  40, 20, 0.008),
(2, 5, 'waterway',  155, 7.8,   900,  45, 20, 0.008),
(4, 5, 'waterway',   35, 1.8,   250,  12, 20, 0.008),
(4, 7, 'waterway',   95, 4.8,   600,  30, 20, 0.008),
(5, 7, 'waterway',   45, 2.3,   300,  15, 20, 0.008),
(5, 9, 'waterway',   50, 2.5,   350,  18, 20, 0.008),
(7, 9, 'waterway',   15, 0.8,   150,   8, 20, 0.008),
(7, 10,'waterway', 155, 7.8,   900,  45, 20, 0.008),
(9, 10,'waterway', 140, 7.0,   850,  42, 20, 0.008),
(9, 11,'waterway',  25, 1.3,   200,  10, 20, 0.008),
(10,11,'waterway',  15, 0.8,   150,   8, 20, 0.008),
-- 长江水运 (武汉→九江→芜湖→南京→上海)
(10,12,'waterway', 225, 11.3, 1200,  60, 20, 0.008),
(11,12,'waterway', 220, 11.0, 1150,  58, 20, 0.008),
(12,13,'waterway', 245, 12.3, 1300,  65, 20, 0.008),
(13,14,'waterway', 345, 17.3, 1800,  90, 20, 0.008),
(14,15,'waterway', 105,  5.3,  600,  30, 20, 0.008),
(15,16,'waterway', 305, 15.3, 1600,  80, 20, 0.008)
ON CONFLICT (from_node_id, to_node_id, transport_mode) DO NOTHING;

-- 3. 运输方式参数表 (对应表4-5)
CREATE TABLE IF NOT EXISTS transport_modes (
    id SERIAL PRIMARY KEY,
    mode_code VARCHAR(10) UNIQUE NOT NULL,
    mode_name VARCHAR(50) NOT NULL,
    base_cost_per_km_ton DECIMAL(10,4) NOT NULL,
    avg_speed_kmh DECIMAL(8,2) NOT NULL,
    damage_rate_per_mil DECIMAL(10,4) NOT NULL DEFAULT 0,  -- 货损率(‰/km)
    carbon_factor_kg DECIMAL(10,4) NOT NULL DEFAULT 0,     -- 碳排放因子(kgCO₂/吨·km)
    capacity_per_unit DECIMAL(10,2) DEFAULT 0,
    reliability DECIMAL(5,2) DEFAULT 0.95,
    is_active BOOLEAN DEFAULT TRUE
);

INSERT INTO transport_modes (mode_code, mode_name, base_cost_per_km_ton, avg_speed_kmh, damage_rate_per_mil, carbon_factor_kg, capacity_per_unit, reliability) VALUES
('road',    '公路运输', 0.85,  60, 0.015, 0.062,  25, 0.92),
('rail',    '铁路运输', 0.38,  75, 0.005, 0.022, 100, 0.97),
('waterway','水路运输', 0.15,  20, 0.002, 0.008, 500, 0.90)
ON CONFLICT (mode_code) DO NOTHING;

-- 4. 货物品类库 (预设有色金属品类)
CREATE TABLE IF NOT EXISTS cargo_categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    category_code VARCHAR(20) UNIQUE NOT NULL,
    default_value_per_ton DECIMAL(12,2) NOT NULL,
    damage_tolerance DECIMAL(8,4) DEFAULT 0.01,
    compatible_modes VARCHAR(20) DEFAULT 'R,T,W',
    stacking_factor DECIMAL(5,2) DEFAULT 1.0,
    is_hazardous BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE
);

INSERT INTO cargo_categories (name, category_code, default_value_per_ton, damage_tolerance, compatible_modes, is_hazardous) VALUES
('锌锭',      'ZINC_INGOT',  22000, 0.008, 'R,T,W', FALSE),
('铜材',      'COPPER',      68000, 0.005, 'R,T,W', FALSE),
('铅锭',      'LEAD_INGOT',  18000, 0.010, 'R,T,W', TRUE),
('精密加工件','PRECISION',  120000, 0.003, 'R,T',   FALSE)
ON CONFLICT (category_code) DO NOTHING;

-- 5. 订单表
CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    order_no VARCHAR(50) UNIQUE NOT NULL,
    cargo_name VARCHAR(100) NOT NULL,
    cargo_category_id INTEGER REFERENCES cargo_categories(id),
    weight_ton DECIMAL(10,2) NOT NULL,
    volume_teu DECIMAL(10,2) DEFAULT 0,
    value_per_ton DECIMAL(10,2) NOT NULL,
    origin_node_id INTEGER NOT NULL REFERENCES nodes(id),
    destination_node_id INTEGER NOT NULL REFERENCES nodes(id),
    time_window_h DECIMAL(8,2) NOT NULL DEFAULT 72,
    is_urgent BOOLEAN DEFAULT FALSE,
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending','optimizing','optimized','executing','completed','cancelled')),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 6. 优化结果表
CREATE TABLE IF NOT EXISTS optimization_results (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    scheme_rank INTEGER DEFAULT 1,
    route_sequence JSONB NOT NULL DEFAULT '[]',
    mode_sequence JSONB NOT NULL DEFAULT '[]',
    total_cost DECIMAL(12,2) NOT NULL DEFAULT 0,
    transport_cost DECIMAL(12,2) DEFAULT 0,
    transship_cost DECIMAL(12,2) DEFAULT 0,
    time_cost DECIMAL(12,2) DEFAULT 0,
    damage_cost DECIMAL(12,2) DEFAULT 0,
    penalty_cost DECIMAL(12,2) DEFAULT 0,
    total_time_h DECIMAL(8,2) DEFAULT 0,
    total_distance_km DECIMAL(10,2) DEFAULT 0,
    total_carbon_kg DECIMAL(10,2) DEFAULT 0,
    convergence_data JSONB DEFAULT '[]',
    route_segments JSONB DEFAULT '[]',
    is_joint BOOLEAN DEFAULT FALSE,
    related_order_ids JSONB DEFAULT '[]',
    ga_params JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT NOW()
);

-- 7. 运单表
CREATE TABLE IF NOT EXISTS waybills (
    id SERIAL PRIMARY KEY,
    waybill_no VARCHAR(50) UNIQUE NOT NULL,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    result_id INTEGER REFERENCES optimization_results(id),
    shipper VARCHAR(100) DEFAULT '',
    consignee VARCHAR(100) DEFAULT '',
    mto VARCHAR(100) DEFAULT '湘通智链多式联运平台',
    container_type VARCHAR(20) DEFAULT '40尺标准柜',
    route_json JSONB DEFAULT '[]',
    hash_signature VARCHAR(64) DEFAULT '',
    status VARCHAR(20) DEFAULT 'draft' CHECK (status IN ('draft','issued','in_transit','completed')),
    issued_at TIMESTAMP DEFAULT NOW(),
    created_at TIMESTAMP DEFAULT NOW()
);

-- 8. 敏感性分析记录表
CREATE TABLE IF NOT EXISTS sensitivity_analyses (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    param_name VARCHAR(50) NOT NULL,
    param_values JSONB DEFAULT '[]',
    optimal_costs JSONB DEFAULT '[]',
    optimal_times JSONB DEFAULT '[]',
    route_switches JSONB DEFAULT '[]',
    created_at TIMESTAMP DEFAULT NOW()
);

-- 9. 运力快照表
CREATE TABLE IF NOT EXISTS capacity_snapshots (
    id SERIAL PRIMARY KEY,
    node_id INTEGER NOT NULL REFERENCES nodes(id),
    mode VARCHAR(10) NOT NULL,
    used_capacity DECIMAL(10,2) DEFAULT 0,
    total_capacity DECIMAL(10,2) DEFAULT 0,
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 10. 碳排放因子参考表
CREATE TABLE IF NOT EXISTS emission_factors (
    id SERIAL PRIMARY KEY,
    mode_code VARCHAR(10) NOT NULL,
    fuel_type VARCHAR(30) DEFAULT 'diesel',
    co2_per_ton_km DECIMAL(10,4) NOT NULL,
    energy_mj_per_ton_km DECIMAL(10,4) DEFAULT 0,
    cbam_eur_per_ton_co2 DECIMAL(10,4) DEFAULT 85.0,
    effective_date DATE DEFAULT '2024-01-01'
);

INSERT INTO emission_factors (mode_code, fuel_type, co2_per_ton_km, energy_mj_per_ton_km, cbam_eur_per_ton_co2) VALUES
('road',     'diesel',        0.062, 0.85, 85.0),
('rail',     'electric',      0.022, 0.30, 85.0),
('waterway', 'heavy_fuel_oil',0.008, 0.12, 85.0)
ON CONFLICT DO NOTHING;

-- 初始化运力快照数据 (每个节点每种模式的模拟数据)
INSERT INTO capacity_snapshots (node_id, mode, used_capacity, total_capacity)
SELECT n.id, m.mode_code,
    ROUND((random() * 0.6 * CASE m.mode_code
        WHEN 'road' THEN n.capacity_road
        WHEN 'rail' THEN n.capacity_rail
        WHEN 'waterway' THEN n.capacity_water
        ELSE 100 END)::numeric, 2),
    CASE m.mode_code
        WHEN 'road' THEN n.capacity_road
        WHEN 'rail' THEN n.capacity_rail
        WHEN 'waterway' THEN n.capacity_water
        ELSE 100 END
FROM nodes n
CROSS JOIN (VALUES ('road'), ('rail'), ('waterway')) AS m(mode_code)
WHERE CASE m.mode_code
    WHEN 'road' THEN n.capacity_road
    WHEN 'rail' THEN n.capacity_rail
    WHEN 'waterway' THEN n.capacity_water
    ELSE 0 END > 0
ON CONFLICT DO NOTHING;

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_arcs_from ON arcs(from_node_id);
CREATE INDEX IF NOT EXISTS idx_arcs_to ON arcs(to_node_id);
CREATE INDEX IF NOT EXISTS idx_arcs_mode ON arcs(transport_mode);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_opt_results_order ON optimization_results(order_id);
CREATE INDEX IF NOT EXISTS idx_waybills_order ON waybills(order_id);
CREATE INDEX IF NOT EXISTS idx_sensitivity_order ON sensitivity_analyses(order_id);
