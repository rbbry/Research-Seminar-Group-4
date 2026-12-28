"""Deterministic optimisation: minimise the makespan with nominal durations (OR-Tools CP-SAT)."""

from __future__ import annotations

from dataclasses import dataclass

from ortools.sat.python import cp_model

from .baseline import Baseline, build_baseline, serial_sgs, start_order
from .instance import Instance


@dataclass(frozen=True)
class SolverInfo:
    status: str  # OPTIMAL (proven) or FEASIBLE (time limit reached)
    lower_bound: float
    runtime_s: float


def solve_deterministic(
    inst: Instance, time_limit_s: float = 60, seed: int = 1, workers: int = 1
) -> tuple[Baseline, SolverInfo]:
    dur = inst.durations
    horizon = sum(dur)
    model = cp_model.CpModel()
    start = [model.new_int_var(0, horizon - d, f"s{j}") for j, d in enumerate(dur)]
    interval = [model.new_fixed_size_interval_var(start[j], dur[j], f"i{j}") for j in range(inst.n)]
    for i, succs in enumerate(inst.successors):
        for j in succs:
            model.add(start[j] >= start[i] + dur[i])
    for k, cap in enumerate(inst.capacities):
        users = [j for j in range(inst.n) if inst.demands[j][k] > 0]
        model.add_cumulative([interval[j] for j in users], [inst.demands[j][k] for j in users], cap)
    model.minimize(start[-1] + dur[-1])

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.random_seed = seed
    solver.parameters.num_workers = workers
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError(f"{inst.name}: solver returned {solver.status_name(status)}")
    # CP-SAT may leave idle gaps that do not affect the makespan; the serial SGS closes them.
    # Keeping the start order, it can only move activities earlier.
    starts = serial_sgs(inst, start_order([solver.value(s) for s in start]), dur)
    info = SolverInfo(solver.status_name(status), solver.best_objective_bound, solver.wall_time)
    return build_baseline(inst, starts, dur), info
