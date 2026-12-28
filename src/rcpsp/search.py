"""Search shared by stochastic optimisation (SAA) and adjustable robust optimisation (budget Γ).

A genetic algorithm over activity lists. The serial SGS turns a list into a schedule with nominal
durations, build_baseline adds the resource flow, and a score rates the baseline schedule. Only
the score differs between the two approaches; start, moves and search budget are the same.

    1. The first population is the deterministic schedule plus random activity lists.
    2. A child takes the beginning and end of its order from one list and the middle from another
       (two-point crossover, Hartmann, 1998). Then some neighbours are swapped and one activity
       is moved to another position.
    3. Parents and children compete, the best ones form the next population.
    4. Repeat until the search budget is used up. The best schedule ever found is returned.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from .instance import Instance
from .random_streams import random_generator
from .resource_flow import BaselineSchedule, build_baseline
from .sgs import serial_sgs

# Scores are compared from left to right and smaller is better, so the second value only
# matters if the first ones are equal.
Score = tuple[float, ...]


@dataclass(frozen=True)
class SearchSettings:
    """Search budget and parameters, identical for both approaches."""

    n_schedules: int = 5000  # a count gives the same result on every computer
    time_limit_s: float = 60  # safety cap only; results are not reproducible if it is reached
    seed: int = 1
    population_size: int = 40
    swap_probability: float = 0.05


@dataclass(frozen=True)
class SearchResult:
    baseline: BaselineSchedule
    score: Score
    n_schedules: int
    runtime_s: float
    time_limit_reached: bool


def random_activity_list(inst: Instance, rng: np.random.Generator) -> list[int]:
    """Repeatedly pick any activity whose predecessors are already in the list."""
    n_missing = [len(p) for p in inst.predecessors]
    eligible, chosen = [0], []
    while eligible:
        j = eligible.pop(rng.integers(len(eligible)))
        chosen.append(j)
        for s in inst.successors[j]:
            n_missing[s] -= 1
            if n_missing[s] == 0:
                eligible.append(s)
    return chosen


def crossover(first: list[int], second: list[int], rng: np.random.Generator) -> list[int]:
    """Beginning and end in the order of `first`, the part between two cuts as in `second`.

    If both parents respect precedence, so does the child.
    """
    cut_1, cut_2 = sorted(rng.integers(0, len(first) + 1, size=2))
    beginning = first[:cut_1]
    middle = [j for j in second if j not in beginning][: cut_2 - cut_1]
    end = [j for j in first if j not in beginning and j not in middle]
    return beginning + middle + end


def swap_neighbours(
    inst: Instance, activity_list: list[int], probability: float, rng: np.random.Generator
) -> list[int]:
    """Swap neighbours with the given probability, unless one must precede the other."""
    new = list(activity_list)
    for p in np.flatnonzero(rng.random(len(new) - 1) < probability):
        if new[p + 1] not in inst.successors[new[p]]:
            new[p], new[p + 1] = new[p + 1], new[p]
    return new


def move_one(inst: Instance, activity_list: list[int], rng: np.random.Generator) -> list[int]:
    """Move one random activity to any position between its predecessors and successors.

    Without this move the search soon produced mostly schedules it already knew.
    """
    new = list(activity_list)
    j = new.pop(rng.integers(1, len(new) - 1))  # never one of the two dummies
    earliest = max(new.index(i) for i in inst.predecessors[j]) + 1
    latest = min(new.index(i) for i in inst.successors[j])
    new.insert(rng.integers(earliest, latest + 1), j)
    return new


def search(
    inst: Instance,
    start: BaselineSchedule,
    score: Callable[[BaselineSchedule], Score],
    settings: SearchSettings,
) -> SearchResult:
    """Best baseline schedule found; never worse than `start`, the deterministic schedule."""
    begin = time.perf_counter()
    rng = random_generator(inst.name, "search", settings.seed)
    scores: dict[tuple[int, ...], Score] = {}  # score of every schedule seen, by start times
    best = start

    def rate(activity_list: list[int]) -> tuple[Score, tuple[int, ...], list[int]]:
        """Decode a list, score its schedule and remember the best schedule."""
        nonlocal best
        starts = serial_sgs(inst, activity_list, inst.durations)
        if starts not in scores:  # different lists often give the same schedule
            baseline = build_baseline(inst, starts)
            scores[starts] = score(baseline)
            if scores[starts] < scores[best.starts]:
                best = baseline
        return scores[starts], starts, activity_list

    scores[start.starts] = score(start)
    size = min(settings.population_size, settings.n_schedules)
    population = [rate(start.order)]
    population += [rate(random_activity_list(inst, rng)) for _ in range(size - 1)]
    n_schedules, time_limit_reached = size, False

    while n_schedules < settings.n_schedules:
        if time.perf_counter() - begin > settings.time_limit_s:
            time_limit_reached = True
            break
        children = []
        for _ in range(min(size, settings.n_schedules - n_schedules)):
            a, b = rng.integers(len(population), size=2)
            child = crossover(population[a][2], population[b][2], rng)
            child = swap_neighbours(inst, child, settings.swap_probability, rng)
            children.append(rate(move_one(inst, child, rng)))
        n_schedules += len(children)
        # Keep one list per schedule, otherwise copies of the best schedule fill the population.
        different = {member[1]: member for member in population + children}
        population = sorted(different.values())[:size]

    runtime = time.perf_counter() - begin
    return SearchResult(best, scores[best.starts], n_schedules, runtime, time_limit_reached)
