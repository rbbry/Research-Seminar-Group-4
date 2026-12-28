"""Stochastic optimisation (SAA): maximise the on-time probability over training scenarios.

The true on-time probability is unknown. Sample average approximation (Kleywegt et al., 2002)
replaces it by the share of training scenarios in which the project meets the deadline.
"""

from __future__ import annotations

import numpy as np

from .instance import Instance
from .resource_flow import BaselineSchedule
from .search import Score, SearchResult, SearchSettings, search
from .simulator import simulate


def saa_score(baseline: BaselineSchedule, training_scenarios: np.ndarray, deadline: float) -> Score:
    """On-time probability first, then expected tardiness, then planned makespan."""
    result = simulate(baseline, training_scenarios, deadline)
    return (
        -float(result.on_time.mean()),  # negative, because the search minimises
        float(result.tardiness.mean()),
        float(baseline.planned_makespan),
    )


def solve_stochastic(
    inst: Instance,
    deterministic: BaselineSchedule,
    training_scenarios: np.ndarray,
    deadline: float,
    settings: SearchSettings,
) -> SearchResult:
    """The function receives training scenarios only and never sees the test scenarios."""
    return search(
        inst, deterministic, lambda b: saa_score(b, training_scenarios, deadline), settings
    )
