"""Baseline schedules: planned start times plus the resource flow between activities."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .instance import Instance


@dataclass(frozen=True)
class Baseline:
    """What every approach outputs and what the simulator executes."""

    starts: tuple[int, ...]
    durations: tuple[int, ...]  # the durations it was planned with
    predecessors: tuple[tuple[int, ...], ...]  # precedence and resource-flow predecessors

    @property
    def planned_makespan(self) -> int:
        return max(s + d for s, d in zip(self.starts, self.durations))

    @property
    def order(self) -> list[int]:
        """Activities by planned start: every predecessor comes before its successors."""
        return start_order(self.starts)


def start_order(starts: Sequence[float]) -> list[int]:
    return sorted(range(len(starts)), key=lambda j: (starts[j], j))


def violations(inst: Instance, starts: Sequence[float], durations: Sequence[float]) -> list[str]:
    """Every broken constraint, as text. An empty list means the schedule is feasible."""
    found = [f"activity {j} starts before 0" for j in range(inst.n) if starts[j] < 0]
    finish = [s + d for s, d in zip(starts, durations)]
    for i, succs in enumerate(inst.successors):
        found += [f"activity {j} starts before {i} ends" for j in succs if starts[j] < finish[i]]
    # Resource use only rises when an activity starts, so checking those moments is enough.
    for t in sorted(set(starts)):
        running = [j for j in range(inst.n) if starts[j] <= t < finish[j]]
        for k, cap in enumerate(inst.capacities):
            used = sum(inst.demands[j][k] for j in running)
            if used > cap:
                found.append(f"resource {k} uses {used} of {cap} at time {t}")
    return found


def serial_sgs(inst: Instance, order: Sequence[int], durations: Sequence[int]) -> tuple[int, ...]:
    """Serial schedule generation scheme: start each activity as early as possible, in list order.

    The list must name every predecessor before its successors.
    """
    preds = inst.predecessors
    horizon = sum(durations) + 1
    free = [[cap] * horizon for cap in inst.capacities]
    starts = [-1] * inst.n
    for j in order:
        if any(starts[i] < 0 for i in preds[j]):
            raise ValueError(f"activity {j} is listed before one of its predecessors")
        needs = [(k, r) for k, r in enumerate(inst.demands[j]) if r > 0]
        t = max((starts[i] + durations[i] for i in preds[j]), default=0)
        while any(free[k][u] < r for k, r in needs for u in range(t, t + durations[j])):
            t += 1
        starts[j] = t
        for k, r in needs:
            for u in range(t, t + durations[j]):
                free[k][u] -= r
    return tuple(starts)


def build_baseline(inst: Instance, starts: Sequence[int], durations: Sequence[int]) -> Baseline:
    """Add a resource flow to a feasible schedule.

    The flow says which activity hands its resource units to which later one. Several flows fit
    the same schedule. Units are taken first from activities that already precede j (this adds
    no new dependency), then from those that finish earliest (this leaves the most slack).
    """
    if problems := violations(inst, starts, durations):
        raise ValueError(f"{inst.name}: infeasible schedule: {problems[0]}")
    finish = [s + d for s, d in zip(starts, durations)]
    preds = [set(p) for p in inst.predecessors]
    ancestors: list[set[int]] = [set() for _ in range(inst.n)]
    held = [{0: cap} for cap in inst.capacities]  # held[k][i]: units i can still pass on

    for j in start_order(starts):
        ancestors[j] = preds[j].union(*(ancestors[i] for i in preds[j]))
        for k, need in enumerate(inst.demands[j]):
            missing = need
            while missing > 0:
                giver = min(
                    (i for i, units in held[k].items() if units > 0 and finish[i] <= starts[j]),
                    key=lambda i: (i not in ancestors[j], finish[i], i),
                )
                units = min(missing, held[k][giver])
                held[k][giver] -= units
                missing -= units
                preds[j].add(giver)
                ancestors[j] |= {giver} | ancestors[giver]
            if need:
                held[k][j] = need
    return Baseline(tuple(starts), tuple(durations), tuple(tuple(sorted(p)) for p in preds))
