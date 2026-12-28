from dataclasses import replace
from itertools import permutations

import numpy as np
import pytest

from rcpsp.deterministic import solve_deterministic
from rcpsp.instance import parse_instance
from rcpsp.resource_flow import build_baseline
from rcpsp.robust import robust_score, solve_robust, upper_deviations
from rcpsp.scenarios import generate_scenarios
from rcpsp.search import SearchSettings, crossover, move_one, random_activity_list, swap_neighbours
from rcpsp.sgs import serial_sgs
from rcpsp.stochastic import saa_score, solve_stochastic

SETTINGS = SearchSettings(n_schedules=1500)


def respects_precedence(inst, activity_list):
    position = {j: p for p, j in enumerate(activity_list)}
    return sorted(activity_list) == list(range(inst.n)) and all(
        position[i] < position[j] for i in range(inst.n) for j in inst.successors[i]
    )


def all_baselines(inst):
    """Every schedule the serial SGS can produce, by trying all activity lists."""
    lists = ((0, *middle, inst.n - 1) for middle in permutations(range(1, inst.n - 1)))
    schedules = {serial_sgs(inst, x, inst.durations) for x in lists if respects_precedence(inst, x)}
    return [build_baseline(inst, starts) for starts in schedules]


def test_all_moves_respect_precedence(random_instance):
    rng = np.random.default_rng(1)
    for seed in range(50):
        inst = random_instance(n=12, seed=seed)
        a, b = random_activity_list(inst, rng), random_activity_list(inst, rng)
        for x in (a, b, crossover(a, b, rng), swap_neighbours(inst, a, 0.5, rng), move_one(inst, a, rng)):
            assert respects_precedence(inst, x)


def test_both_approaches_find_the_best_schedule_of_small_projects(random_instance):
    for seed in range(8):
        inst = random_instance(n=8, seed=seed)
        start = build_baseline(inst, solve_deterministic(inst).starts)
        baselines = all_baselines(inst)
        training = generate_scenarios(inst, 50, "training", "high", seed=1)
        deadline = 1.1 * start.planned_makespan
        found = solve_stochastic(inst, start, training, deadline, SETTINGS)
        assert found.score == min(saa_score(b, training, deadline) for b in baselines)
        deviations = upper_deviations(inst, "medium", 0.9)
        found = solve_robust(inst, start, deviations, 2, SETTINGS)
        assert found.score == min(robust_score(b, deviations, 2) for b in baselines)


@pytest.fixture
def real_case(data_dir):
    inst = parse_instance(data_dir / "j30" / "j3022_1.sm")
    start = build_baseline(inst, solve_deterministic(inst).starts)
    training = generate_scenarios(inst, 100, "training", "medium", seed=1)
    return inst, start, training, 1.1 * start.planned_makespan


def test_result_is_reproducible_and_at_least_as_good_as_the_start(real_case):
    inst, start, training, deadline = real_case
    first, second = (solve_stochastic(inst, start, training, deadline, SETTINGS) for _ in range(2))
    assert first.baseline == second.baseline
    assert first.n_schedules == 1500 and not first.time_limit_reached
    # The reported score belongs to the returned schedule.
    assert first.score == saa_score(first.baseline, training, deadline)
    assert first.score < saa_score(start, training, deadline)
    assert first.baseline.planned_makespan >= start.planned_makespan  # which is optimal


def test_robust_result_is_at_least_as_good_as_the_start(real_case):
    inst, start, _, _ = real_case
    deviations = upper_deviations(inst, "medium", 0.9)
    found = solve_robust(inst, start, deviations, 5, SETTINGS)
    assert found.score <= robust_score(start, deviations, 5)


def test_time_limit_is_reported(real_case):
    inst, start, training, deadline = real_case
    found = solve_stochastic(inst, start, training, deadline, replace(SETTINGS, time_limit_s=0))
    assert found.time_limit_reached and found.n_schedules == SETTINGS.population_size


def test_saa_score_ranks_as_documented(example):
    baseline = build_baseline(example, (0, 0, 3, 0, 2, 7, 10, 12))
    scenarios = np.array([[0, 3, b, 2, 7, 3, 2, 0] for b in (2, 4, 6)], dtype=float)
    # Makespans 12, 12, 14 against a deadline of 13: on time in 2 of 3, tardiness 1 in one.
    assert saa_score(baseline, scenarios, 13) == pytest.approx((-2 / 3, 1 / 3, 12))
