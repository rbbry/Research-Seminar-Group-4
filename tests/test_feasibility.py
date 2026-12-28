"""Schedules of the hand-made example, given as start times of (start, A, B, C, D, E, F, end)."""

import pytest

from rcpsp.feasibility import is_feasible, precedence_violations, resource_violations, violations
from rcpsp.instance import parse_instance

GOOD = (0, 0, 3, 0, 2, 7, 10, 12)


def test_feasible_schedule(example):
    assert violations(example, GOOD, example.durations) == []
    assert is_feasible(example, GOOD, example.durations)


def test_precedence_violation(example):
    starts = (0, 0, 2, 0, 2, 7, 10, 12)  # B starts at 2, but A finishes at 3
    assert precedence_violations(example, starts, example.durations) == [
        "activity 2 starts before activity 1 has finished"
    ]
    assert not is_feasible(example, starts, example.durations)


def test_negative_start_time(example):
    starts = (0, -1, 3, 0, 2, 7, 10, 12)
    assert "activity 1 starts before time 0" in violations(example, starts, example.durations)


def test_resource_violation(example):
    # D at time 6 overlaps with B (1 + 2 workers) and E (1 + 3 workers), never more than 4.
    assert resource_violations(example, (0, 0, 3, 0, 6, 7, 13, 15), example.durations) == []
    # E moved to time 4 overlaps with B and D: 2 + 1 + 3 = 6 of 4 workers.
    assert resource_violations(example, (0, 0, 3, 0, 2, 4, 10, 12), example.durations) == [
        "resource 0 needs 6 of 4 units at time 4"
    ]


def test_units_are_free_again_at_the_finish_time(example):
    # B starts exactly when A finishes. If A takes one day longer, the same start is infeasible.
    longer = (0, 4, 4, 2, 7, 3, 2, 0)
    assert not is_feasible(example, GOOD, longer)


def test_real_instances(data_dir):
    for name in ("j301_1", "j3048_10"):
        inst = parse_instance(data_dir / "j30" / f"{name}.sm")
        # One activity after the other is always feasible, everything at once never is.
        one_by_one = [sum(inst.durations[:j]) for j in range(inst.n)]
        assert is_feasible(inst, one_by_one, inst.durations)
        assert precedence_violations(inst, [0] * inst.n, inst.durations)
        assert resource_violations(inst, [0] * inst.n, inst.durations)


def test_wrong_number_of_start_times(example):
    with pytest.raises(ValueError, match="expected 8"):
        violations(example, (0, 0, 3), example.durations)
