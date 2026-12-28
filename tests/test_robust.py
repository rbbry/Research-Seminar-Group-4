from itertools import combinations

import numpy as np
import pytest

from rcpsp.instance import parse_instance
from rcpsp.resource_flow import build_baseline
from rcpsp.robust import upper_deviations, worst_case_makespan
from rcpsp.scenarios import LEVELS, generate_scenarios
from rcpsp.sgs import serial_sgs
from rcpsp.simulator import simulate


def brute_force_worst_case(inst, baseline, deviations, gamma):
    """Simulate every possible set of at most gamma deviating activities."""
    scenarios = []
    for size in range(gamma + 1):
        for deviating in combinations(range(1, inst.n - 1), size):
            durations = np.array(inst.durations, dtype=float)
            durations[list(deviating)] += deviations[list(deviating)]
            scenarios.append(durations)
    return simulate(baseline, np.array(scenarios), deadline=0).makespan.max()


@pytest.mark.parametrize("level", LEVELS)
def test_dynamic_programme_equals_brute_force(random_instance, level):
    for seed in range(10):
        inst = random_instance(n=10, seed=seed)
        baseline = build_baseline(inst, serial_sgs(inst, range(inst.n), inst.durations))
        deviations = upper_deviations(inst, level, 0.9)
        for gamma in (0, 1, 2, 4, 8):
            expected = brute_force_worst_case(inst, baseline, deviations, gamma)
            assert worst_case_makespan(baseline, deviations, gamma) == pytest.approx(expected)


def test_dynamic_programme_on_a_real_instance(data_dir):
    inst = parse_instance(data_dir / "j30" / "j3013_1.sm")
    baseline = build_baseline(inst, serial_sgs(inst, range(inst.n), inst.durations))
    deviations = upper_deviations(inst, "medium", 0.9)
    expected = brute_force_worst_case(inst, baseline, deviations, gamma=2)
    assert worst_case_makespan(baseline, deviations, gamma=2) == pytest.approx(expected)


def test_worst_case_of_the_example(example):
    # Critical path A-B-E-F = 3 + 4 + 3 + 2 = 12. At medium variability durations can double.
    baseline = build_baseline(example, (0, 0, 3, 0, 2, 7, 10, 12))
    deviations = upper_deviations(example, "medium", 0.9)
    assert worst_case_makespan(baseline, deviations, 0) == 12
    # One deviation: D (7 longer) finishes at 16 and F at 18. B (4 longer) would only give 16.
    assert worst_case_makespan(baseline, deviations, 1) == 18
    # All activities double: 24.
    assert worst_case_makespan(baseline, deviations, 6) == 24


def test_worst_case_is_the_adjustable_one(random_instance):
    """Start times that adjust freely give the same worst case as the railway rule.

    Durations only get longer in the worst case, so no activity could start before its planned start.
    """
    for seed in range(10):
        inst = random_instance(n=10, seed=seed)
        baseline = build_baseline(inst, serial_sgs(inst, range(inst.n), inst.durations))
        deviations = upper_deviations(inst, "medium", 0.9)
        for gamma in (1, 3):
            worst = 0.0
            for deviating in combinations(range(1, inst.n - 1), gamma):
                finish = np.zeros(inst.n)
                for j in baseline.order:  # as early as possible, planned starts are ignored
                    start = max((finish[i] for i in baseline.predecessors[j]), default=0)
                    finish[j] = start + inst.durations[j] + (deviations[j] if j in deviating else 0)
                worst = max(worst, finish[-1])
            assert worst_case_makespan(baseline, deviations, gamma) == pytest.approx(worst)


def test_upper_deviations(example):
    d = np.array(example.durations, dtype=float)
    assert upper_deviations(example, "low", 0.9) == pytest.approx(np.sqrt(d))
    assert upper_deviations(example, "medium", 0.9) == pytest.approx(d)
    assert upper_deviations(example, "high", 0.9) == pytest.approx(1.3026 * d, rel=1e-4)
    # Durations exceed nominal + deviation never at low and medium, in 10% of cases at high.
    for level, share in (("low", 0), ("medium", 0), ("high", 0.1)):
        x = generate_scenarios(example, 100_000, "training", level, seed=1)[:, 1:-1]
        limit = (d + upper_deviations(example, level, 0.9))[1:-1]
        assert (x > limit).mean() == pytest.approx(share, abs=0.005)
