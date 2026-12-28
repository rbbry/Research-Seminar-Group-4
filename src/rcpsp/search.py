"""Genetic algorithm over activity lists, shared by stochastic and robust optimisation.

An activity list names every activity after its predecessors. The serial SGS turns a list into a
schedule, build_baseline adds the resource flow, and `score` rates the result. Only `score`
differs between the approaches, so they are compared with the same search effort.

Two-point crossover and swaps of neighbours follow Hartmann (1998). Each child also has one random
activity moved to another allowed position: without this the search soon generated mostly schedules
it already knew. All operators keep the precedence order intact. The best of parents and children
survive.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from .baseline import Baseline, build_baseline, serial_sgs
from .instance import Instance

Score = tuple[float, ...]  # compared from left to right, smaller is better


@dataclass(frozen=True)
class SearchInfo:
    score: Score
    n_schedules: int
    runtime_s: float


def random_list(inst: Instance, rng: np.random.Generator) -> list[int]:
    missing = [len(p) for p in inst.predecessors]
    eligible, order = [0], []
    while eligible:
        j = eligible.pop(rng.integers(len(eligible)))
        order.append(j)
        for s in inst.successors[j]:
            missing[s] -= 1
            if missing[s] == 0:
                eligible.append(s)
    return order


def crossover(mother: list[int], father: list[int], rng: np.random.Generator) -> list[int]:
    """Start and end in the mother's order, the middle part in the father's."""
    q1, q2 = sorted(rng.integers(0, len(mother) + 1, 2))
    child = mother[:q1]
    used = set(child)
    middle = [j for j in father if j not in used][: q2 - q1]
    used.update(middle)
    return child + middle + [j for j in mother if j not in used]


def mutate(inst: Instance, order: list[int], rate: float, rng: np.random.Generator) -> list[int]:
    order = list(order)
    for i in np.flatnonzero(rng.random(len(order) - 1) < rate):
        if order[i + 1] not in inst.successors[order[i]]:
            order[i], order[i + 1] = order[i + 1], order[i]
    return order


def move_one(inst: Instance, order: list[int], rng: np.random.Generator) -> list[int]:
    """Move a random activity anywhere between its last predecessor and first successor."""
    order = list(order)
    j = order.pop(rng.integers(1, len(order) - 1))
    earliest = max(order.index(i) for i in inst.predecessors[j]) + 1
    latest = min(order.index(i) for i in inst.successors[j])
    order.insert(rng.integers(earliest, latest + 1), j)
    return order


def search(
    inst: Instance,
    initial: Baseline,
    score: Callable[[Baseline], Score],
    n_schedules: int,
    seed: int,
    population: int = 40,
    mutation_rate: float = 0.05,
) -> tuple[Baseline, SearchInfo]:
    """Best baseline among `n_schedules` generated ones, never worse than `initial`.

    The limit is a number of schedules, not a time, so results do not depend on the computer.
    """
    begin = time.perf_counter()
    rng = np.random.default_rng(seed)
    scores: dict[tuple[int, ...], Score] = {}  # by start times; many lists give the same schedule
    best: Baseline | None = None

    def rate(order: list[int]) -> tuple[Score, tuple[int, ...], list[int]]:
        nonlocal best
        starts = serial_sgs(inst, order, inst.durations)
        if starts not in scores:
            baseline = build_baseline(inst, starts, inst.durations)
            scores[starts] = score(baseline)
            if best is None or scores[starts] < scores[best.starts]:
                best = baseline
        return scores[starts], starts, order

    people = [rate(initial.order)]
    people += [rate(random_list(inst, rng)) for _ in range(min(population, n_schedules) - 1)]
    generated = len(people)
    while generated < n_schedules:
        children = []
        for _ in range(min(population, n_schedules - generated)):
            a, b = rng.integers(len(people), size=2)
            child = crossover(people[a][2], people[b][2], rng)
            children.append(rate(move_one(inst, mutate(inst, child, mutation_rate, rng), rng)))
        generated += len(children)
        # Keep one list per schedule, otherwise copies of the best one take over.
        unique = {starts: (value, starts, order) for value, starts, order in people + children}
        people = sorted(unique.values())[:population]
    return best, SearchInfo(scores[best.starts], generated, time.perf_counter() - begin)
