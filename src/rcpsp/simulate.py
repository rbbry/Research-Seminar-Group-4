"""Execute a baseline schedule on scenarios and measure the outcome.

Execution rule ("railway", Lamas & Demeulemeester, 2016), identical for all approaches:
actual start = max(planned start, finish of all predecessors incl. resource-flow predecessors).
"""

from __future__ import annotations

import numpy as np

from .baseline import Baseline
from .instance import Instance

_EPS = 1e-9  # guards the deadline comparison against floating-point error


def simulate(baseline: Baseline, scenarios: np.ndarray) -> np.ndarray:
    """Actual start times, shape (scenarios, activities), for durations of the same shape."""
    starts = np.zeros(scenarios.shape)
    finish = np.zeros(scenarios.shape)
    for j in baseline.order:
        starts[:, j] = baseline.starts[j]
        if baseline.predecessors[j]:
            latest = finish[:, list(baseline.predecessors[j])].max(axis=1)
            starts[:, j] = np.maximum(starts[:, j], latest)
        finish[:, j] = starts[:, j] + scenarios[:, j]
    return starts


def on_time(makespans: np.ndarray, deadline: float) -> np.ndarray:
    return makespans <= deadline + _EPS


def evaluate(baseline: Baseline, scenarios: np.ndarray, deadline: float) -> dict[str, float]:
    starts = simulate(baseline, scenarios)
    makespans = (starts + scenarios).max(axis=1)
    return {
        "planned_makespan": float(baseline.planned_makespan),
        "deadline": float(deadline),
        "on_time_probability": float(on_time(makespans, deadline).mean()),
        "expected_tardiness": float(np.maximum(0, makespans - deadline).mean()),
        "expected_makespan": float(makespans.mean()),
        "p90_makespan": float(np.percentile(makespans, 90)),
        "mean_start_deviation": float((starts - np.array(baseline.starts)).mean()),
    }


def on_time_ceiling(inst: Instance, scenarios: np.ndarray, deadline: float) -> float:
    """Upper bound on the on-time probability of ANY schedule, whatever the approach.

    In each scenario no schedule can finish before the critical path, nor before the total work
    on any resource divided by its capacity. The true best value may be well below this bound.
    """
    finish = np.zeros(scenarios.shape)
    for j, preds in enumerate(inst.predecessors):
        ready = finish[:, list(preds)].max(axis=1) if preds else 0
        finish[:, j] = ready + scenarios[:, j]
    work = scenarios @ np.array(inst.demands) / np.array(inst.capacities)
    shortest_possible = np.maximum(finish[:, -1], work.max(axis=1))
    return float(on_time(shortest_possible, deadline).mean())
