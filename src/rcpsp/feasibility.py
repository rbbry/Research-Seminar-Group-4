"""Check whether a schedule respects precedence and resource constraints.

The check does not use any solver or simulator code, so it can be used to verify them. It takes
start times and durations separately, because realised durations differ from nominal ones.
"""

from __future__ import annotations

from collections.abc import Sequence

from .instance import Instance


def precedence_violations(
    inst: Instance, starts: Sequence[float], durations: Sequence[float]
) -> list[str]:
    """Activities that start before time 0 or before a predecessor has finished."""
    found = [f"activity {j} starts before time 0" for j in range(inst.n) if starts[j] < 0]
    for i, succs in enumerate(inst.successors):
        for j in succs:
            if starts[j] < starts[i] + durations[i]:
                found.append(f"activity {j} starts before activity {i} has finished")
    return found


def resource_violations(
    inst: Instance, starts: Sequence[float], durations: Sequence[float]
) -> list[str]:
    """Moments at which the running activities need more than the capacity.

    Resource use only rises when an activity starts, so checking all start times is enough.
    An activity occupies its resources from its start up to, but not including, its finish.
    """
    found = []
    for t in sorted(set(starts)):
        running = [j for j in range(inst.n) if starts[j] <= t < starts[j] + durations[j]]
        for k, capacity in enumerate(inst.capacities):
            used = sum(inst.demands[j][k] for j in running)
            if used > capacity:
                found.append(f"resource {k} needs {used} of {capacity} units at time {t}")
    return found


def violations(inst: Instance, starts: Sequence[float], durations: Sequence[float]) -> list[str]:
    """Every violated constraint as a sentence. An empty list means the schedule is feasible."""
    if len(starts) != inst.n or len(durations) != inst.n:
        raise ValueError(f"expected {inst.n} start times and durations")
    return precedence_violations(inst, starts, durations) + resource_violations(
        inst, starts, durations
    )


def is_feasible(inst: Instance, starts: Sequence[float], durations: Sequence[float]) -> bool:
    """True if the schedule violates no constraint."""
    return not violations(inst, starts, durations)
