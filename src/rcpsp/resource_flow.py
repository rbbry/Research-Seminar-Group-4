"""Baseline schedules: planned start times plus the resource flow between activities.

The resource flow says which activity passes how many resource units to which later activity. An
activity then waits for everyone it receives units from. This keeps the execution within the
resource capacities, whatever the durations turn out to be.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .feasibility import violations
from .instance import Instance
from .sgs import activity_list_of


@dataclass(frozen=True)
class Flow:
    """`giver` passes `units` of `resource` to `receiver`."""

    giver: int
    receiver: int
    resource: int
    units: int


@dataclass(frozen=True)
class BaselineSchedule:
    """What every approach produces and what the simulator executes."""

    starts: tuple[int, ...]  # planned start times
    durations: tuple[int, ...]  # nominal durations
    flows: tuple[Flow, ...]
    predecessors: tuple[tuple[int, ...], ...]  # precedence and resource-flow predecessors

    @property
    def planned_makespan(self) -> int:
        return self.starts[-1]  # start of the dummy end activity

    @property
    def order(self) -> list[int]:
        """Activities by planned start, so that predecessors always come first."""
        return activity_list_of(self.starts)


def build_baseline(inst: Instance, starts: Sequence[int]) -> BaselineSchedule:
    """Add a resource flow to a feasible schedule with nominal durations.

    Usually several flows fit the same schedule. Rule used here, for every approach:
      1. take units from activities that already come before the receiver, directly or
         indirectly, because this adds no new dependency;
      2. then from the activity that finishes first, because this leaves the most slack.
    """
    if problems := violations(inst, starts, inst.durations):
        raise ValueError(f"{inst.name}: infeasible schedule: {problems[0]}")

    finish = [s + d for s, d in zip(starts, inst.durations)]
    predecessors = [set(p) for p in inst.predecessors]
    all_before: list[set[int]] = [set() for _ in range(inst.n)]  # direct and indirect
    # available[k][i]: units of resource k that activity i can still pass on after its finish.
    # At the beginning the dummy start activity holds the full capacity.
    available = [{0: capacity} for capacity in inst.capacities]
    flows = []

    for j in activity_list_of(starts):
        for i in predecessors[j]:
            all_before[j] |= {i} | all_before[i]
        for k, demand in enumerate(inst.demands[j]):
            missing = demand
            while missing > 0:
                givers = [i for i, units in available[k].items() if units and finish[i] <= starts[j]]
                giver = min(givers, key=lambda i: (i not in all_before[j], finish[i], i))
                units = min(missing, available[k][giver])
                available[k][giver] -= units
                missing -= units
                flows.append(Flow(giver, j, k, units))
                predecessors[j].add(giver)
                all_before[j] |= {giver} | all_before[giver]
            if demand:
                available[k][j] = demand
    return BaselineSchedule(
        starts=tuple(starts),
        durations=inst.durations,
        flows=tuple(flows),
        predecessors=tuple(tuple(sorted(p)) for p in predecessors),
    )
