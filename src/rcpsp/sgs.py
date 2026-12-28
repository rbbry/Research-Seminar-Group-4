"""Serial schedule generation scheme (serial SGS)."""

from __future__ import annotations

from collections.abc import Sequence

from .instance import Instance


def serial_sgs(
    inst: Instance, activity_list: Sequence[int], durations: Sequence[int]
) -> tuple[int, ...]:
    """Start times when every activity, in list order, starts as early as possible.

    The list must contain every activity once, each one after all its predecessors. An activity
    never moves activities that were scheduled before it.
    """
    if sorted(activity_list) != list(range(inst.n)):
        raise ValueError("the activity list must contain every activity exactly once")
    predecessors = inst.predecessors
    horizon = sum(durations) + 1  # one activity after the other always fits
    free = [[capacity] * horizon for capacity in inst.capacities]  # free[resource][period]
    starts: dict[int, int] = {}

    for j in activity_list:
        if any(i not in starts for i in predecessors[j]):
            raise ValueError(f"activity {j} is listed before one of its predecessors")
        needs = [(k, units) for k, units in enumerate(inst.demands[j]) if units > 0]
        t = max((starts[i] + durations[i] for i in predecessors[j]), default=0)
        # Move the start forward until the resources suffice in every period of the activity.
        while any(free[k][p] < units for k, units in needs for p in range(t, t + durations[j])):
            t += 1
        starts[j] = t
        for k, units in needs:
            for p in range(t, t + durations[j]):
                free[k][p] -= units
    return tuple(starts[j] for j in range(inst.n))


def activity_list_of(starts: Sequence[float]) -> list[int]:
    """Activities ordered by start time; ties by number, which respects precedence in PSPLIB."""
    return sorted(range(len(starts)), key=lambda j: (starts[j], j))
