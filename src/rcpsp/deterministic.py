"""Deterministic optimisation: minimise the makespan with nominal durations.

Constraint programming model, solved with OR-Tools CP-SAT:
    minimise    start of the dummy end activity
    subject to  start[j] >= start[i] + d[i]            for every precedence relation (i, j)
                total demand of running activities <= capacity, for every resource and time
"""

from __future__ import annotations

from dataclasses import dataclass

from ortools.sat.python import cp_model

from .instance import Instance
from .sgs import activity_list_of, serial_sgs


@dataclass(frozen=True)
class DeterministicResult:
    """Start times and what the solver reported about them."""

    starts: tuple[int, ...]
    makespan: int
    status: str  # OPTIMAL (proven) or FEASIBLE (time limit reached before the proof)
    lower_bound: int  # no schedule can have a shorter makespan
    runtime_s: float


def _build_model(inst: Instance) -> tuple[cp_model.CpModel, list[cp_model.IntVar]]:
    model = cp_model.CpModel()
    durations = inst.durations
    horizon = sum(durations)
    starts = [model.new_int_var(0, horizon - d, f"start_{j}") for j, d in enumerate(durations)]
    # An interval variable ties start, duration and finish of an activity together.
    intervals = [
        model.new_fixed_size_interval_var(starts[j], durations[j], f"activity_{j}")
        for j in range(inst.n)
    ]
    for i, succs in enumerate(inst.successors):
        for j in succs:
            model.add(starts[j] >= starts[i] + durations[i])
    for k, capacity in enumerate(inst.capacities):
        users = [j for j in range(inst.n) if inst.demands[j][k] > 0]
        model.add_cumulative(
            [intervals[j] for j in users], [inst.demands[j][k] for j in users], capacity
        )
    model.minimize(starts[-1])  # the dummy end activity starts when the project is finished
    return model, starts


def solve_deterministic(
    inst: Instance, time_limit_s: float = 60, seed: int = 1
) -> DeterministicResult:
    """Shortest schedule found within the time limit."""
    model, start_vars = _build_model(inst)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.random_seed = seed
    solver.parameters.num_workers = 1  # several workers would make the result vary between runs
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError(f"{inst.name}: no schedule found ({solver.status_name(status)})")

    # CP-SAT may leave idle time that does not affect the makespan. Rebuilding the schedule in
    # the same order with the serial SGS closes such gaps; no activity can start later.
    solver_starts = [solver.value(var) for var in start_vars]
    starts = serial_sgs(inst, activity_list_of(solver_starts), inst.durations)
    return DeterministicResult(
        starts=starts,
        makespan=starts[-1],
        status=solver.status_name(status),
        lower_bound=round(solver.best_objective_bound),
        runtime_s=solver.wall_time,
    )
