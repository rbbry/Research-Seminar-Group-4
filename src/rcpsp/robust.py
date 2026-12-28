"""Adjustable robust optimisation (budget Γ): minimise the worst-case makespan.

Worst case after Bertsimas & Sim (2004): at most Γ activities take their nominal duration plus
their upper deviation, all others take their nominal duration.

Adjustable (Bruni et al., 2017; Bold & Goerigk, 2021): the order of activities and the resource
flow are fixed before the project starts, the actual start times adjust to the durations.
"""

from __future__ import annotations

import numpy as np

from .instance import Instance
from .resource_flow import BaselineSchedule
from .search import Score, SearchResult, SearchSettings, search


def upper_deviations(inst: Instance, level: str, high_quantile: float) -> np.ndarray:
    """How much longer than nominal each activity can take in the worst case.

    At low and medium variability this is the true maximum: sqrt(d) and d. Exp(d) has no
    maximum, so its `high_quantile` is used: with 0.9 the deviation is about 1.3 d.
    """
    d = np.array(inst.durations, dtype=float)
    if level == "low":
        return np.sqrt(d)
    if level == "medium":
        return d
    if level == "high":
        return -d * np.log(1 - high_quantile) - d  # quantile of Exp(d) minus nominal duration
    raise ValueError(f"unknown variability level {level!r}")


def worst_case_makespan(baseline: BaselineSchedule, deviations: np.ndarray, gamma: int) -> float:
    """Exact worst case for a fixed baseline schedule, by dynamic programming.

    finish[j, g] is the latest finish of activity j if at most g activities up to and including
    j deviate. Activity j either keeps its nominal duration, or it uses one of the g deviations
    and leaves g - 1 for the activities before it. The start follows the railway rule.
    """
    finish = np.zeros((len(baseline.starts), gamma + 1))
    for j in baseline.order:
        # start[g]: latest start of j if at most g activities before it deviate
        start = np.full(gamma + 1, float(baseline.starts[j]))
        for i in baseline.predecessors[j]:
            start = np.maximum(start, finish[i])
        finish[j] = start + baseline.durations[j]
        deviating = start[:-1] + baseline.durations[j] + deviations[j]
        finish[j, 1:] = np.maximum(finish[j, 1:], deviating)
    return float(finish[-1, gamma])


def robust_score(baseline: BaselineSchedule, deviations: np.ndarray, gamma: int) -> Score:
    """Worst-case makespan first, then planned makespan."""
    return worst_case_makespan(baseline, deviations, gamma), float(baseline.planned_makespan)


def solve_robust(
    inst: Instance,
    deterministic: BaselineSchedule,
    deviations: np.ndarray,
    gamma: int,
    settings: SearchSettings,
) -> SearchResult:
    """The function receives no scenarios at all, only the upper deviations."""
    return search(inst, deterministic, lambda b: robust_score(b, deviations, gamma), settings)
