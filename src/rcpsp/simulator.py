"""Execute a baseline schedule on scenarios with the railway execution rule.

Railway rule (Lamas & Demeulemeester, 2016): no activity starts before its planned start.
    actual start = max(planned start, latest finish of all predecessors
                                      and resource-flow predecessors)
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .resource_flow import BaselineSchedule

_TOLERANCE = 1e-9  # so that rounding errors like 1.1 * 50 = 55.00000000000001 do no harm


@dataclass(frozen=True)
class SimulationResult:
    """Outcome per scenario (rows); starts and deviations also per activity (columns)."""

    starts: np.ndarray
    start_deviations: np.ndarray  # actual minus planned start, never negative
    makespan: np.ndarray
    tardiness: np.ndarray  # time by which the deadline is missed, 0 if it is met
    on_time: np.ndarray  # True if the deadline is met


def actual_starts(baseline: BaselineSchedule, scenarios: np.ndarray) -> np.ndarray:
    """Actual start times in every scenario, following the railway rule."""
    starts = np.zeros(scenarios.shape)
    finish = np.zeros(scenarios.shape)
    # One activity after the other, but all scenarios at once: a column holds all scenarios.
    for j in baseline.order:
        starts[:, j] = baseline.starts[j]
        for i in baseline.predecessors[j]:
            starts[:, j] = np.maximum(starts[:, j], finish[:, i])
        finish[:, j] = starts[:, j] + scenarios[:, j]
    return starts


def simulate(baseline: BaselineSchedule, scenarios: np.ndarray, deadline: float) -> SimulationResult:
    """Execute the baseline schedule in every scenario (one row of durations per scenario)."""
    if scenarios.ndim != 2 or scenarios.shape[1] != len(baseline.starts):
        raise ValueError(f"expected one column for each of the {len(baseline.starts)} activities")
    starts = actual_starts(baseline, scenarios)
    makespan = starts[:, -1]  # the dummy end activity starts when the project is finished
    return SimulationResult(
        starts=starts,
        start_deviations=starts - np.array(baseline.starts),
        makespan=makespan,
        tardiness=np.maximum(0, makespan - deadline),
        on_time=makespan <= deadline + _TOLERANCE,
    )
