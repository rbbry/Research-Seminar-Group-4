"""Stochastic optimisation (SAA): maximise the on-time probability over training scenarios.

SAA replaces the unknown true probability by the share of training scenarios that finish by the
deadline (Kleywegt et al., 2002).
"""

from __future__ import annotations

import numpy as np

from .baseline import Baseline
from .instance import Instance
from .search import Score, SearchInfo, search
from .simulate import on_time, simulate


def saa_score(baseline: Baseline, training: np.ndarray, deadline: float) -> Score:
    """On-time probability (negated); equal ones are ranked by expected tardiness."""
    makespans = (simulate(baseline, training) + training).max(axis=1)
    return (
        -float(on_time(makespans, deadline).mean()),
        float(np.maximum(0, makespans - deadline).mean()),
    )


def solve_stochastic(
    inst: Instance, initial: Baseline, training: np.ndarray, deadline: float, n_schedules: int, seed: int
) -> tuple[Baseline, SearchInfo]:
    """`initial` is the deterministic baseline, where the search starts."""
    return search(inst, initial, lambda b: saa_score(b, training, deadline), n_schedules, seed)
