"""Robust optimisation (Γ): minimise the worst-case makespan within the uncertainty budget Γ.

At most Γ activities take their maximum duration d + deviation, all others take d
(Bertsimas & Sim, 2004).
"""

from __future__ import annotations

import numpy as np

from .baseline import Baseline
from .instance import Instance
from .search import Score, SearchInfo, search


def max_deviations(inst: Instance, level: str, high_quantile: float) -> np.ndarray:
    """Largest overrun per activity that the robust approach protects against.

    Low and medium variability have a true maximum. Exp(d) has none, so its `high_quantile`
    is used instead (0.9 gives a deviation of about 1.3 d).
    """
    d = np.array(inst.durations, dtype=float)
    if level == "low":
        return np.sqrt(d)
    if level == "medium":
        return d
    if level == "high":
        return d * (-np.log(1 - high_quantile) - 1)
    raise ValueError(f"unknown variability level {level!r}")


def worst_case_makespan(baseline: Baseline, deviations: np.ndarray, gamma: int) -> float:
    """Longest path through the baseline's network with at most `gamma` deviations.

    finish[j][g] is the latest possible finish of j when at most g activities up to and
    including j deviate: either j keeps its nominal duration, or it uses up one deviation.
    """
    finish = np.zeros((len(baseline.starts), gamma + 1))
    for j in baseline.order:
        start = np.full(gamma + 1, float(baseline.starts[j]))
        for i in baseline.predecessors[j]:
            np.maximum(start, finish[i], out=start)
        finish[j] = start + baseline.durations[j]
        finish[j, 1:] = np.maximum(finish[j, 1:], start[:-1] + baseline.durations[j] + deviations[j])
    return float(finish[:, gamma].max())


def solve_robust(
    inst: Instance, initial: Baseline, deviations: np.ndarray, gamma: int, n_schedules: int, seed: int
) -> tuple[Baseline, SearchInfo]:
    """`initial` is the deterministic baseline, where the search starts."""

    def score(baseline: Baseline) -> Score:
        # Equal worst cases are ranked by planned makespan.
        return worst_case_makespan(baseline, deviations, gamma), float(baseline.planned_makespan)

    return search(inst, initial, score, n_schedules, seed)
