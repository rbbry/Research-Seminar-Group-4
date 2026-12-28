from dataclasses import replace

import numpy as np
import pytest

from rcpsp.deterministic import solve_deterministic
from rcpsp.feasibility import is_feasible, precedence_violations
from rcpsp.instance import load_instances, parse_instance
from rcpsp.resource_flow import build_baseline
from rcpsp.scenarios import LEVELS, generate_scenarios
from rcpsp.sgs import serial_sgs
from rcpsp.simulator import simulate


def some_baselines(data_dir):
    """One instance per J30 parameter setting, each with a simple feasible baseline schedule."""
    for inst in load_instances(data_dir / "j30")[::10]:
        yield inst, build_baseline(inst, serial_sgs(inst, range(inst.n), inst.durations))


def example_scenarios() -> np.ndarray:
    """The hand-made example with B taking 2, 4 and 6 days."""
    return np.array([[0, 3, b, 2, 7, 3, 2, 0] for b in (2, 4, 6)], dtype=float)


def test_a_nominal_durations_reproduce_the_baseline(data_dir):
    for inst, baseline in some_baselines(data_dir):
        nominal = np.array([inst.durations], dtype=float)
        result = simulate(baseline, nominal, deadline=baseline.planned_makespan)
        assert (result.starts[0] == baseline.starts).all()
        assert result.makespan[0] == baseline.planned_makespan
        assert result.on_time[0] and result.tardiness[0] == 0


def test_b_every_simulated_schedule_is_feasible(data_dir):
    for inst, baseline in some_baselines(data_dir):
        for level in LEVELS:
            scenarios = generate_scenarios(inst, 10, "training", level, seed=1)
            for starts, durations in zip(simulate(baseline, scenarios, 0).starts, scenarios):
                assert is_feasible(inst, starts, durations)


def test_b_would_fail_without_the_resource_flow(data_dir):
    """Shows why the flow is needed: with precedence relations only, capacities are exceeded."""
    inst = parse_instance(data_dir / "j30" / "j3013_1.sm")
    baseline = build_baseline(inst, serial_sgs(inst, range(inst.n), inst.durations))
    without_flow = replace(baseline, predecessors=inst.predecessors)
    scenarios = generate_scenarios(inst, 10, "training", "medium", seed=1)
    for starts, durations in zip(simulate(without_flow, scenarios, 0).starts, scenarios):
        assert precedence_violations(inst, starts, durations) == []
        assert not is_feasible(inst, starts, durations)


def test_c_hand_made_example(example):
    baseline = build_baseline(example, solve_deterministic(example).starts)
    result = simulate(baseline, example_scenarios(), deadline=13)
    # With B = 2 the project cannot gain a day: E is planned for day 7 and does not start earlier.
    assert result.makespan.tolist() == [12, 12, 14]
    assert result.on_time.tolist() == [True, True, False]
    assert result.tardiness.tolist() == [0, 0, 1]
    # With B = 6, activity E (number 5) starts at 9 instead of 7, F and the end follow 2 days late.
    assert result.start_deviations[2].tolist() == [0, 0, 0, 0, 0, 2, 2, 2]


def test_c_hand_made_example_without_planned_starts(example):
    """The same project if every activity could start as soon as possible: 11, 12, 14."""
    baseline = build_baseline(example, solve_deterministic(example).starts)
    # All planned starts at 0 switch the railway rule off. The activity numbers are then the
    # execution order, which is allowed here because all predecessors have lower numbers.
    result = simulate(replace(baseline, starts=(0,) * 8), example_scenarios(), deadline=13)
    assert result.makespan.tolist() == [11, 12, 14]


def test_every_start_follows_the_railway_rule(data_dir):
    inst = parse_instance(data_dir / "j30" / "j3013_1.sm")
    baseline = build_baseline(inst, serial_sgs(inst, range(inst.n), inst.durations))
    scenarios = generate_scenarios(inst, 50, "training", "high", seed=1)
    for starts, durations in zip(simulate(baseline, scenarios, 0).starts, scenarios):
        for j in range(inst.n):
            finishes = [starts[i] + durations[i] for i in baseline.predecessors[j]]
            assert starts[j] == max([baseline.starts[j], *finishes])


def test_deadline_met_exactly_counts_as_on_time(example):
    baseline = build_baseline(example, solve_deterministic(example).starts)
    durations = np.array([[0, 3, 4, 2, 7, 3, 3.2, 0]])  # makespan 13.2 = 12 + 10%
    assert simulate(baseline, durations, deadline=1.1 * 12).on_time[0]


def test_wrong_shape_is_rejected(example):
    baseline = build_baseline(example, (0, 0, 3, 0, 2, 7, 10, 12))
    with pytest.raises(ValueError, match="8 activities"):
        simulate(baseline, np.zeros((5, 32)), deadline=10)
