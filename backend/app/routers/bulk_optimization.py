"""大宗货物换装优化 — GA优化引擎 API (Bulk)"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.orm import Session
from typing import Optional
import json
import uuid
from datetime import datetime

from app.database import get_db
from app.models.bulk import BulkOrder, BulkResult
from app.models.network import Node, Arc
from app.models.transport import TransportMode
from app.schemas.optimization import OptimizationTaskResponse

router = APIRouter()
_task_store: dict = {}


def _update_bulk_task(task_id: str, **kwargs):
    if task_id in _task_store:
        _task_store[task_id].update(kwargs)


def _run_bulk_ga(task_id: str, order_id: int, ga_params: dict):
    from app.database import SessionLocal
    from app.engine.ga_solver import GASolver
    from app.engine.bulk_fitness import BulkFitnessCalculator

    db = SessionLocal()
    try:
        _update_bulk_task(task_id, status="running", progress=0.0, current_gen=0)

        order = db.query(BulkOrder).filter(BulkOrder.id == order_id).first()
        if not order:
            _update_bulk_task(task_id, status="failed", message="订单不存在")
            return

        order.status = "optimizing"
        db.commit()

        nodes = {n.id: n for n in db.query(Node).all()}
        arcs = list(db.query(Arc).filter(Arc.is_active == True).all())
        modes = {m.mode_code: m for m in db.query(TransportMode).all()}

        # 构建图: {(from_id, to_id): [Arc, ...]}
        graph = {}
        for arc in arcs:
            key = (arc.from_node_id, arc.to_node_id)
            if key not in graph:
                graph[key] = []
            graph[key].append(arc)

        # 进度回调
        def progress_cb(gen: int, best_fit: float, avg_fit: float, total_gen: int):
            _update_bulk_task(task_id,
                        current_gen=gen,
                        total_generations=total_gen,
                        progress=round(gen / total_gen, 4),
                        best_fitness=round(best_fit, 2))

        # 创建求解器
        solver = GASolver(
            graph=graph,
            nodes=nodes,
            modes=modes,
            pop_size=ga_params.get("pop_size", 100),
            max_generations=ga_params.get("max_generations", 200),
            crossover_rate=ga_params.get("crossover_rate", 0.80),
            mutation_rate=ga_params.get("mutation_rate", 0.15),
            elite_count=ga_params.get("elite_count", 5),
            tournament_size=ga_params.get("tournament_size", 3),
            stagnation_limit=ga_params.get("stagnation_limit", 30),
            progress_callback=progress_cb,
        )

        # 适应度计算器
        calc = BulkFitnessCalculator(
            weight_ton=order.weight_ton,
            batch_size_ton=order.batch_size_ton,
            transship_limit=order.transship_limit,
            nodes=nodes,
            modes=modes,
        )

        solutions = solver.evolve(
            origin_id=order.origin_node_id,
            dest_id=order.destination_node_id,
            fitness_calc=calc,
        )

        # 统计换装枢纽利用率
        hub_usage = {}
        for rank, (chrom, cost_detail) in enumerate(solutions[:5], 1):
            transship_count = 0
            for i in range(1, len(chrom.route) - 1):
                if chrom.modes[i - 1] != chrom.modes[i]:
                    node_id = chrom.route[i]
                    hub_usage[str(node_id)] = hub_usage.get(str(node_id), 0) + 1
                    transship_count += 1

            result = BulkResult(
                order_id=order_id,
                scheme_rank=rank,
                route_sequence=json.dumps(chrom.route),
                mode_sequence=json.dumps(chrom.modes),
                total_cost=cost_detail.get("total", 0),
                transport_cost=cost_detail.get("transport", 0),
                transship_cost=cost_detail.get("transship", 0),
                hub_utilization=json.dumps(hub_usage),
                transship_count=transship_count,
                total_time_h=cost_detail.get("total_time", 0),
                total_distance_km=cost_detail.get("total_distance", 0),
                total_carbon_kg=cost_detail.get("total_carbon", 0),
                route_segments=json.dumps(cost_detail.get("segments", [])),
                convergence_data=json.dumps(solver.convergence_history),
                ga_params=json.dumps(ga_params or {}),
                created_at=datetime.now(),
            )
            db.add(result)

        order.status = "optimized"
        order.updated_at = datetime.now()
        db.commit()

        _update_bulk_task(task_id, status="completed", progress=1.0,
                    message=f"优化完成！找到{len(solutions)}个可行方案")

    except Exception as e:
        _update_bulk_task(task_id, status="failed", message=str(e))
        try:
            db.rollback()
            order = db.query(BulkOrder).filter(BulkOrder.id == order_id).first()
            if order: order.status = "pending"; db.commit()
        except: pass
    finally:
        db.close()


@router.post("/bulk/optimization/single", response_model=OptimizationTaskResponse, summary="大宗单批次换装优化")
def bulk_optimize_single(
    body: dict,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    order_id = body.get("order_id")
    ga_params = body.get("ga_params") or {}
    order = db.query(BulkOrder).filter(BulkOrder.id == order_id).first()
    if not order: raise HTTPException(404, "订单不存在")

    task_id = str(uuid.uuid4())[:8]
    _task_store[task_id] = {
        "task_id": task_id, "status": "pending", "progress": 0.0,
        "current_gen": 0, "total_generations": ga_params.get("max_generations", 200),
        "message": "等待执行...", "best_fitness": None,
    }
    background_tasks.add_task(_run_bulk_ga, task_id, order_id, ga_params)
    return _task_store[task_id]


@router.get("/bulk/optimization/tasks/{task_id}", summary="大宗任务状态")
def bulk_task_status(task_id: str):
    task = _task_store.get(task_id)
    if not task: raise HTTPException(404, "任务不存在")
    return task


@router.get("/bulk/optimization/results/{order_id}", summary="大宗优化结果")
def bulk_results(order_id: int, db: Session = Depends(get_db)):
    results = db.query(BulkResult).filter(
        BulkResult.order_id == order_id
    ).order_by(BulkResult.scheme_rank).all()

    return [{
        "id": r.id, "order_id": r.order_id, "scheme_rank": r.scheme_rank,
        "route_sequence": r.get_route_sequence(), "mode_sequence": r.get_mode_sequence(),
        "total_cost": r.total_cost, "transport_cost": r.transport_cost,
        "transship_cost": r.transship_cost,
        "hub_utilization": r.get_hub_utilization(),
        "transship_count": r.transship_count,
        "total_time_h": r.total_time_h, "total_distance_km": r.total_distance_km,
        "total_carbon_kg": r.total_carbon_kg,
        "convergence_data": r.get_convergence_data(),
        "route_segments": r.get_route_segments(),
        "created_at": r.created_at.isoformat() if r.created_at else None,
    } for r in results]


@router.get("/bulk/optimization/convergence/{result_id}", summary="大宗收敛曲线")
def bulk_convergence(result_id: int, db: Session = Depends(get_db)):
    result = db.query(BulkResult).filter(BulkResult.id == result_id).first()
    if not result: raise HTTPException(404, "结果不存在")
    return result.get_convergence_data()
