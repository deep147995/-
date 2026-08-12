"""FastAPI 主入口 — 有色金属多式联运智能决策与调度平台"""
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
        description="面向湖南省有色金属多式联运的全链路智能决策平台",
        lifespan=lifespan,
    )

    # CORS
    origins = [o.strip() for o in settings.cors_origins.split(",")]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册路由
    from app.routers import (
        orders, optimization, sensitivity, nodes,
        waybills, environment, network_admin, dashboard, reference, auth,
        nf_orders, nf_optimization, bulk_orders, bulk_optimization,
    )
    app.include_router(auth.router, prefix="/api", tags=["用户认证"])
    app.include_router(nf_orders.router, prefix="/api", tags=["有色金属-NF订单"])
    app.include_router(nf_optimization.router, prefix="/api", tags=["有色金属-NF优化"])
    app.include_router(bulk_orders.router, prefix="/api", tags=["大宗货物-订单"])
    app.include_router(bulk_optimization.router, prefix="/api", tags=["大宗货物-优化"])
    app.include_router(orders.router, prefix="/api", tags=["订单管理"])
    app.include_router(optimization.router, prefix="/api", tags=["智能优化"])
    app.include_router(sensitivity.router, prefix="/api", tags=["敏感性分析"])
    app.include_router(nodes.router, prefix="/api", tags=["节点监控"])
    app.include_router(waybills.router, prefix="/api", tags=["电子运单"])
    app.include_router(environment.router, prefix="/api", tags=["环保追踪"])
    app.include_router(network_admin.router, prefix="/api/admin", tags=["网络管理"])
    app.include_router(dashboard.router, prefix="/api", tags=["运力看板"])
    app.include_router(reference.router, prefix="/api", tags=["参考数据"])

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
