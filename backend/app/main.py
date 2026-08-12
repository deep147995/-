"""FastAPI 主入口 — 多式联运路径智能查询平台"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import get_settings
from app.database import init_db, engine, Base
from app.seed.seed import run_seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动时初始化数据库并填充种子数据"""
    settings = get_settings()
    print(f"🚀 启动 {settings.app_name} v{settings.app_version}")

    # 创建表
    Base.metadata.create_all(bind=engine)

    # 填充种子数据
    run_seed()

    print("✅ 数据库初始化完成")
    yield
    print("👋 应用关闭")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="面向湖南省多式联运的全链路智能路径查询与比价平台",
        lifespan=lifespan,
    )

    # CORS
    origins = [o.strip() for o in settings.cors_origins.split(",")]
    if "*" in origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=False,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    else:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # 注册路由
    from app.routers import auth, nodes, network_admin, dashboard, reference
    from app.routers import route_query, inquiry, shipment, report, prediction, approval, analytics, payment
    app.include_router(auth.router, prefix="/api", tags=["用户认证"])
    app.include_router(nodes.router, prefix="/api", tags=["节点查询"])
    app.include_router(network_admin.router, prefix="/api/admin", tags=["网络管理"])
    app.include_router(dashboard.router, prefix="/api", tags=["数据看板"])
    app.include_router(reference.router, prefix="/api", tags=["参考数据"])
    app.include_router(route_query.router, prefix="/api", tags=["路径查询"])
    app.include_router(inquiry.router, prefix="/api", tags=["询价报价"])
    app.include_router(shipment.router, prefix="/api", tags=["运输订单"])
    app.include_router(report.router, prefix="/api", tags=["报告导出"])
    app.include_router(prediction.router, prefix="/api", tags=["需求预测"])
    app.include_router(approval.router, prefix="/api", tags=["订单审核"])
    app.include_router(analytics.router, prefix="/api", tags=["数据分析"])
    app.include_router(payment.router, prefix="/api", tags=["支付结算"])

    @app.get("/")
    def root():
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
        }

    @app.get("/api/health")
    def health():
        return {"status": "ok", "version": settings.app_version}

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
