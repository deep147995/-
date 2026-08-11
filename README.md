# 🏗️ 有色金属多式联运智能决策与调度平台

**Nonferrous Multi-modal Optimization Platform**

面向湖南省有色金属多式联运的全链路智能决策平台，将论文第2-4章的数学模型（网络建模、换装优化、GA路径求解）完整工程化落地。

---

## 🚀 快速启动

### 方式一：Docker Compose（推荐）

```bash
# 1. 克隆/进入项目目录
cd 信息平台

# 2. 一键启动（PostgreSQL + Backend + Frontend）
docker-compose up -d

# 3. 访问
# 前端: http://localhost:5173
# 后端API文档: http://localhost:8000/docs
# 健康检查: http://localhost:8000/api/health
```

### 方式二：本地开发启动

#### 后端

```bash
cd backend
pip install -r requirements.txt
python -m app.seed.seed    # 初始化种子数据
uvicorn app.main:app --reload --port 8000
```

#### 前端

```bash
cd frontend
npm install
npm run dev
```

---

## 📦 项目结构

```
信息平台/
├── docker-compose.yml           # 一键部署编排
├── init_db.sql                  # 完整数据库初始化SQL
├── README.md
├── backend/                     # Python FastAPI 后端
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py              # FastAPI入口
│       ├── config.py            # 配置管理
│       ├── database.py          # 数据库连接
│       ├── models/              # ORM模型 (Node, Arc, Order, Waybill...)
│       ├── schemas/             # Pydantic请求/响应模型
│       ├── routers/             # API路由 (9个模块)
│       ├── engine/              # ⭐ GA算法引擎核心
│       │   ├── chromosome.py    #   变长双序列编码
│       │   ├── fitness.py       #   适应度函数 (公式4.1-4.7)
│       │   ├── ga_solver.py     #   GA主求解器
│       │   ├── dijkstra.py      #   K最短路径验证
│       │   └── sensitivity.py   #   敏感性分析引擎
│       ├── services/            # 业务逻辑层
│       └── seed/                # 种子数据 (16节点+弧段+参数)
└── frontend/                    # Vue 3 + TypeScript 前端
    ├── Dockerfile
    ├── package.json
    └── src/
        ├── main.ts              # 应用入口
        ├── App.vue
        ├── router/              # 路由配置 (10个页面)
        ├── stores/              # Pinia状态管理
        ├── api/                 # Axios API封装
        ├── types/               # TypeScript类型
        ├── views/               # 页面组件
        │   ├── Layout.vue       #   主布局 (侧边栏+顶栏)
        │   ├── Dashboard.vue    #   首页看板
        │   ├── OrderManager.vue #   订单管理
        │   ├── optimization/    #   ⭐ 智能优化中心
        │   ├── monitoring/      #   节点监控
        │   ├── decision/        #   方案决策(帕累托)
        │   ├── emission/        #   环保追踪(CBAM)
        │   ├── waybill/         #   电子运单(区块链)
        │   ├── scheduling/      #   协同调度
        │   ├── visualization/   #   路径可视化
        │   └── admin/           #   系统设置
        └── assets/styles/       # 全局样式(深蓝+橙黄主题)
```

---

## 🧬 核心功能模块

### 1. 智能路由优化引擎 ⭐
- **单批次优化**: 输入起终点、货量、货值、时效 → GA求解器 → 最优路径
- **多情景对比**: 同一页面并排对比高/低价值货物的差异化方案
- **GA收敛曲线**: 实时展示每代最优/平均适应度变化
- **方案排名**: 自动输出Top-5最优方案，含详细成本分解

### 2. 换装节点效能监控
- **16节点看板**: 郴州→上海港走廊全部关键节点
- **饱和度热力图**: 公/铁/水运力利用率实时监控
- **瓶颈告警**: 饱和度>80%自动标红
- **替代建议**: 拥堵节点智能推荐替代方案

### 3. 成本拆解与多方案决策
- **雷达图**: 5方案×5维度对比（运输/换装/时间/货损/碳排放）
- **瀑布图**: 从基础运费到综合总成本的成本构成
- **帕累托前沿**: 成本vs时间的双目标优化前沿

### 4. 环保与合规追踪
- **碳排放计算器**: 分段×分方式碳排放详情
- **CBAM预估**: 欧盟碳关税成本估算
- **减排对比**: vs纯公路运输的减排量和比例

### 5. "一单制"电子运单
- **自动生成**: 优化方案→一键生成标准运单
- **全程路径**: 含多式联运经营人+各分段承运人
- **区块链存证**: SHA-256哈希+验证功能

### 6. 多批次协同调度
- **订单池**: 批量选择+联合优化
- **拼单方案**: 共享干线运力，输出比单独运输更优的拼单结果
- **运力看板**: 公/铁/水剩余运力实时展示

### 7. 路径可视化与追踪
- **力导向图**: 节点+弧段网络拓扑
- **模拟追踪**: 货物从起点经中转节点到终点的动画
- **时间轴**: 计划vs实际到达时间对比

### 8. 系统管理
- **网络编辑器**: CRUD节点/弧段/运输方式参数
- **货物品类库**: 预设锌锭/铜材/铅锭/精密件，支持扩展

---

## 🔬 GA算法实现细节

严格按论文第4章实现：

| 组件 | 实现 | 对应论文 |
|------|------|----------|
| 编码 | 变长双序列 (route + modes) | 4.4.1节 |
| 适应度 | C_transport + C_transship + C_time + C_damage + C_penalty | 公式4.1-4.7 |
| 选择 | 锦标赛选择 (size=3) | 4.4.1节 |
| 交叉 | 基于共同中间节点的单点交叉 | 4.4.1节 |
| 变异 | 3种算子: 方式切换/节点替换/路径重连 | 4.4.1节 |
| 精英保留 | Top-5直接进入下一代 | — |
| 早停 | 连续30代无改进自动终止 | — |

---

## 📡 API端点速查

启动后端后访问 `http://localhost:8000/docs` 查看完整Swagger文档。

| 模块 | 端点 | 说明 |
|------|------|------|
| 订单 | `POST /api/orders` | 创建订单 |
| 订单 | `GET /api/orders/pool` | 订单池 |
| 优化 | `POST /api/optimization/single` | ⭐ 单批次优化 |
| 优化 | `POST /api/optimization/compare` | 多情景对比 |
| 优化 | `POST /api/optimization/joint` | 联合调度 |
| 优化 | `GET /api/optimization/results/{order_id}` | 获取优化结果 |
| 优化 | `GET /api/optimization/convergence/{result_id}` | 收敛曲线数据 |
| 优化 | `GET /api/optimization/pareto/{order_id}` | 帕累托前沿 |
| 敏感性 | `POST /api/sensitivity/analyze` | ⭐ 敏感性分析 |
| 节点 | `GET /api/nodes` | 节点列表 |
| 节点 | `GET /api/nodes/bottlenecks` | 瓶颈告警 |
| 运单 | `POST /api/waybills/generate` | 生成运单 |
| 运单 | `GET /api/waybills/{id}/verify` | 验证哈希 |
| 环保 | `GET /api/environment/carbon/{result_id}` | 碳排放 |
| 环保 | `GET /api/environment/cbam/{result_id}` | CBAM预估 |
| 看板 | `GET /api/dashboard/statistics` | 统计数据 |
| 管理 | `POST /api/admin/nodes` | 新增节点 |

---

## 🎨 设计规范

- **配色**: 深蓝 `#0d1b2a` (科技/物流) + 橙黄 `#f0a500` (有色金属/高价值)
- **布局**: 左侧220px侧边栏 + 右侧卡片式工作区 + 标签页
- **交互动画**: 数字滚动、进度条脉冲、淡入上浮
- **图表**: ECharts 5 (雷达图/瀑布图/散点图/折线图/力导向图)

---

## 🗺️ 网络数据

预置湖南省16个关键节点 (N01-N16)，覆盖湘南矿产产区到上海港的完整多式联运走廊：

```
郴州(N01) → 衡阳(N02) → 株洲(N03/N04) → 湘潭(N05/N06)
  → 长沙(N07/N08/N09) → 岳阳(N10/N11)
  → [长江水运] → 武汉(N12) → 九江(N13) → 芜湖(N14) → 南京(N15)
  → 上海洋山港(N16)
```

网络包含 **55条弧段**（公路24条 + 铁路12条 + 水运19条），覆盖湘江+长江黄金水道。

---

## 📋 典型操作流程

### 端到端测试场景
1. **创建订单**: 锌锭100吨，郴州(N01)→上海港(N16)，时效72h，货值22000元/吨
2. **开始优化**: 进入"智能优化中心" → 选择订单 → 点击"开始优化"
3. **观察进度**: 进度条从0%→100%，收敛曲线实时更新
4. **查看结果**: 5个方案按总成本排名，选择最优方案
5. **成本拆解**: 切换"成本拆解"标签→瀑布图展示各部分成本
6. **敏感性分析**: 切换"敏感性分析"标签→拖动货值滑块→观察拐点
7. **生成运单**: 进入"电子运单"→选择方案→一键生成→验证哈希
8. **环保评估**: 进入"环保追踪"→查看碳排放+CBAM关税

---

## 🧪 测试

```bash
# 后端单元测试
cd backend
pytest tests/ -v

# API测试: 访问 http://localhost:8000/docs 手动测试
```

---

## 📝 许可证

本项目为物流设计大赛参赛作品，仅供学术研究与竞赛使用。

---

## 👥 关于"湘通智链"

"湘通智链"是面向湖南省有色金属产业的多式联运信息服务品牌，致力于通过智能算法优化物流路径、降低综合成本、响应碳边境调节机制(CBAM)，为有色金属行业提供一站式智能决策支持。
