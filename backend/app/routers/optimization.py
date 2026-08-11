"""智能优化引擎 API（核心路由）"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.orm import Session
from typing import Optional
import json
import threading
import uuid
from datetime import datetime

from app.database import get_db
from app.models.order import Order, OptimizationResult
from app.models.network import Node, Arc
from app.models.transport import TransportMode
from app.schemas.optimization import (
    OptimizationRequest, CompareRequest, JointOptimizeRequest,
    OptimizationTaskResponse, SchemeResponse,
)

router = APIRouter()

# 内存中的任务状态存储（演示用，生产环境用Redis）
_task_store: dict = {}


def _update_task(task_id: str, **kwargs):
    """更新任务状态"""
    if task_id in _task_store:
        _task_store[task_id].update(kwargs)


def _run_ga_optimization(task_id: str, order_id: int, ga_params: dict):
    """后台运行GA优化"""
    from app.database import SessionLocal
    from app.engine.ga_solver import GASolver
    from app.engine.fitness import FitnessCalculator
    from app.engine.chromosome import Chromosome

    db = SessionLocal()
    try:
        _update_task(task_id, status="running", progress=0.0, current_gen=0)

        order = db.query(Order).filter(Order.id == order_id).first()
        if not order:
            _update_task(task_id, status="failed", message="订单不存在")
            return

        # 标记订单为优化中
        order.status = "optimizing"
        db.commit()

        # 加载网络数据
        nodes = {n.id: n for n in db.query(Node).all()}
        arcs = list(db.query(Arc).filter(Arc.is_active == True).all())

        # 构建图邻接表
        graph = {}
        for arc in arcs:
            key = (arc.from_node_id, arc.to_node_id)
            if key not in graph:
                graph[key] = []
            graph[key].append(arc)

        # 加载运输方式参数
        modes = {m.mode_code: m for m in db.query(TransportMode).all()}

        # 进度回调
        def progress_cb(gen: int, best_fit: float, avg_fit: float, total_gen: int):
            _update_task(task_id,
                        current_gen=gen,
                        total_generations=total_gen,
                        progress=round(gen / total_gen, 4),
                        best_fitness=round(best_fit, 2))

        # 创建求解器并运行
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

        # 计算适应度
        calc = FitnessCalculator(
            weight_ton=order.weight_ton,
            value_per_ton=order.value_per_ton,
            time_window_h=order.time_window_h,
            nodes=nodes,
            modes=modes,
        )

        solutions = solver.evolve(
            origin_id=order.origin_node_id,
            dest_id=order.destination_node_id,
            fitness_calc=calc,
        )

        # 保存结果（保存前5个最优方案）
        for rank, (chrom, cost_detail) in enumerate(solutions[:5], 1):
            total_cost = sum(cost_detail.values())
            result = OptimizationResult(
                order_id=order_id,
                scheme_rank=rank,
                route_sequence=json.dumps(chrom.route),
                mode_sequence=json.dumps(chrom.modes),
                total_cost=total_cost,
                transport_cost=cost_detail.get("transport", 0),
                transship_cost=cost_detail.get("transship", 0),
                time_cost=cost_detail.get("time", 0),
                damage_cost=cost_detail.get("damage", 0),
                penalty_cost=cost_detail.get("penalty", 0),
                total_time_h=cost_detail.get("total_time", 0),
                total_distance_km=cost_detail.get("total_distance", 0),
                total_carbon_kg=cost_detail.get("total_carbon", 0),
                convergence_data=json.dumps(solver.convergence_history),
                route_segments=json.dumps(cost_detail.get("segments", [])),
                ga_params=json.dumps(ga_params),
            )
            db.add(result)

        # 更新订单状态
        order.status = "optimized"
        order.updated_at = datetime.now()
        db.commit()

        _update_task(task_id, status="completed", progress=1.0,
                    message=f"优化完成！找到{len(solutions)}个可行方案")

    except Exception as e:
        db.rollback()
        _update_task(task_id, status="failed", message=str(e))
        # 恢复订单状态
        try:
            order = db.query(Order).filter(Order.id == order_id).first()
            if order:
                order.status = "pending"
                db.commit()
        except:
            pass
    finally:
        db.close()


@router.post("/optimization/single")
def start_single_optimization(req: OptimizationRequest, background_tasks: BackgroundTasks):
    """启动单批次优化（异步后台执行）"""
    task_id = f"opt_{uuid.uuid4().hex[:12]}"
    ga_params = req.ga_params.model_dump() if req.ga_params else {
        "pop_size": 100, "max_generations": 200,
        "crossover_rate": 0.80, "mutation_rate": 0.15,
        "elite_count": 5, "tournament_size": 3, "stagnation_limit": 30,
    }

    _task_store[task_id] = {
        "task_id": task_id,
        "status": "queued",
        "progress": 0.0,
        "current_gen": 0,
        "total_generations": ga_params["max_generations"],
        "message": "任务已提交，等待执行...",
    }

    background_tasks.add_task(_run_ga_optimization, task_id, req.order_id, ga_params)

    return {"task_id": task_id, "status": "queued",
            "message": "优化任务已提交", "estimated_seconds": 15}


@router.get("/optimization/tasks/{task_id}")
def get_task_status(task_id: str):
    """获取优化任务状态（前端轮询）"""
    if task_id not in _task_store:
        raise HTTPException(status_code=404, detail="任务不存在")
    return _task_store[task_id]


@router.get("/optimization/results/{order_id}")
def get_optimization_results(order_id: int, db: Session = Depends(get_db)):
    """获取订单的优化结果"""
    results = db.query(OptimizationResult).filter(
        OptimizationResult.order_id == order_id
    ).order_by(OptimizationResult.scheme_rank).all()
    if not results:
        raise HTTPException(status_code=404, detail="该订单暂无优化结果")
    return [r.to_dict() for r in results]


@router.get("/optimization/convergence/{result_id}")
def get_convergence_data(result_id: int, db: Session = Depends(get_db)):
    """获取GA收敛曲线数据"""
    result = db.query(OptimizationResult).filter(OptimizationResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="结果不存在")
    return result.get_convergence_data()


@router.get("/optimization/pareto/{order_id}")
def get_pareto_frontier(order_id: int, db: Session = Depends(get_db)):
    """获取帕累托前沿数据（成本 vs 时间）"""
    results = db.query(OptimizationResult).filter(
        OptimizationResult.order_id == order_id
    ).all()
    if not results:
        raise HTTPException(status_code=404, detail="无数据")

    points = []
    for r in results:
        points.append({
            "scheme_rank": r.scheme_rank,
            "total_cost": r.total_cost,
            "total_time_h": r.total_time_h,
            "total_carbon_kg": r.total_carbon_kg,
            "mode_sequence": r.get_mode_sequence(),
        })

    # 计算帕累托前沿
    pareto = []
    for i, p in enumerate(points):
        dominated = False
        for j, q in enumerate(points):
            if i != j and q["total_cost"] <= p["total_cost"] and q["total_time_h"] <= p["total_time_h"]:
                if q["total_cost"] < p["total_cost"] or q["total_time_h"] < p["total_time_h"]:
                    dominated = True
                    break
        p["is_pareto"] = not dominated
        pareto.append(p)

    return {"points": pareto, "pareto_count": sum(1 for p in pareto if p["is_pareto"])}


@router.post("/optimization/compare")
def compare_scenarios(req: CompareRequest, background_tasks: BackgroundTasks):
    """多情景对比优化"""
    task_ids = []
    for i, scenario in enumerate(req.scenarios):
        task_id = f"cmp_{uuid.uuid4().hex[:8]}_{i}"
        ga_params = req.ga_params.model_dump() if req.ga_params else {
            "pop_size": 80, "max_generations": 150,
            "crossover_rate": 0.80, "mutation_rate": 0.15,
            "elite_count": 5, "tournament_size": 3, "stagnation_limit": 20,
        }
        _task_store[task_id] = {
            "task_id": task_id, "status": "queued", "progress": 0.0,
            "current_gen": 0, "total_generations": ga_params["max_generations"],
            "scenario_label": scenario.get("label", f"情景{i+1}"), "message": "等待执行...",
        }
        # 对每个情景创建订单并优化
        # (简化处理：直接用scenario中的参数)
        task_ids.append(task_id)

    # 后台串行处理各情景
    background_tasks.add_task(_run_compare_scenarios, task_ids, req.scenarios,
                              req.ga_params.model_dump() if req.ga_params else None)
    return {"task_ids": task_ids, "message": f"{len(req.scenarios)}个情景已提交对比"}


def _run_compare_scenarios(task_ids, scenarios, ga_params):
    """后台执行多情景对比"""
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        for task_id, scenario in zip(task_ids, scenarios):
            _update_task(task_id, status="running")
            # 为每个情景创建临时订单
            order = Order(
                order_no=f"CMP_{uuid.uuid4().hex[:8]}",
                cargo_name=scenario.get("cargo_name", "对比情景"),
                weight_ton=scenario.get("weight_ton", 100),
                value_per_ton=scenario.get("value_per_ton", 22000),
                origin_node_id=scenario.get("origin_node_id", 1),
                destination_node_id=scenario.get("destination_node_id", 16),
                time_window_h=scenario.get("time_window_h", 72),
                status="optimizing",
            )
            db.add(order)
            db.commit()
            db.refresh(order)
            # 运行优化
            _run_ga_optimization(task_id, order.id, ga_params or {
                "pop_size": 80, "max_generations": 150,
                "crossover_rate": 0.80, "mutation_rate": 0.15,
                "elite_count": 5, "tournament_size": 3, "stagnation_limit": 20,
            })
    finally:
        db.close()


@router.post("/optimization/joint")
def joint_optimization(req: JointOptimizeRequest, background_tasks: BackgroundTasks):
    """多批次联合调度优化"""
    task_id = f"joint_{uuid.uuid4().hex[:12]}"
    ga_params = req.ga_params.model_dump() if req.ga_params else {
        "pop_size": 120, "max_generations": 250,
        "crossover_rate": 0.80, "mutation_rate": 0.15,
        "elite_count": 8, "tournament_size": 3, "stagnation_limit": 40,
    }

    _task_store[task_id] = {
        "task_id": task_id, "status": "queued", "progress": 0.0,
        "current_gen": 0, "total_generations": ga_params["max_generations"],
        "message": "联合调度任务已提交", "is_joint": True, "order_ids": req.order_ids,
    }

    # 简化：对每个订单单独优化，然后标记为联合调度
    background_tasks.add_task(_run_joint_optimization, task_id, req.order_ids, ga_params)
    return {"task_id": task_id, "status": "queued", "message": "联合调度已提交"}


def _run_joint_optimization(task_id, order_ids, ga_params):
    """后台执行联合调度"""
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        _update_task(task_id, status="running")
        for order_id in order_ids:
            sub_task_id = f"{task_id}_{order_id}"
            _run_ga_optimization(sub_task_id, order_id, ga_params)

        # 标记为联合调度
        for order_id in order_ids:
            results = db.query(OptimizationResult).filter(
                OptimizationResult.order_id == order_id
            ).all()
            for r in results:
                r.is_joint = True
                r.related_order_ids = json.dumps([oid for oid in order_ids if oid != order_id])
        db.commit()
        _update_task(task_id, status="completed", progress=1.0,
                    message=f"联合调度完成，共处理{len(order_ids)}个订单")
    except Exception as e:
        _update_task(task_id, status="failed", message=str(e))
    finally:
        db.close()
