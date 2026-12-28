from collections import defaultdict

import pytest

from rcpsp.instance import load_instances
from rcpsp.resource_flow import build_baseline
from rcpsp.sgs import serial_sgs


def test_flow_of_the_example(example):
    baseline = build_baseline(example, (0, 0, 3, 0, 2, 7, 10, 12))
    passed = {(f.giver, f.receiver): f.units for f in baseline.flows}
    # Activities 1 to 6 are A to F. A and C start with 2 workers each, A passes both to B,
    # C passes one to D and one to E, and B passes both to E. F needs 2: D and E both come
    # before F already, D finishes first and passes its one worker, E passes the other.
    assert passed == {(0, 1): 2, (0, 3): 2, (1, 2): 2, (3, 4): 1, (2, 5): 2, (3, 5): 1,
                      (4, 6): 1, (5, 6): 1}
    # C before E is the only dependency that was not in the project already.
    new = {(i, j) for j in range(8) for i in baseline.predecessors[j] if i not in example.predecessors[j]}
    assert new == {(3, 5)}
    assert baseline.planned_makespan == 12


def test_every_unit_is_accounted_for(data_dir):
    for inst in load_instances(data_dir / "j30")[::10]:
        baseline = build_baseline(inst, serial_sgs(inst, range(inst.n), inst.durations))
        received, given = defaultdict(int), defaultdict(int)
        for f in baseline.flows:
            assert f.units > 0
            assert baseline.starts[f.giver] + inst.durations[f.giver] <= baseline.starts[f.receiver]
            assert f.giver in baseline.predecessors[f.receiver]
            received[f.receiver, f.resource] += f.units
            given[f.giver, f.resource] += f.units
        for k, capacity in enumerate(inst.capacities):
            assert given[0, k] <= capacity
            for j in range(1, inst.n):
                assert received[j, k] == inst.demands[j][k]
                assert given[j, k] <= inst.demands[j][k]
        for j in range(inst.n):  # no precedence relation got lost
            assert set(inst.predecessors[j]) <= set(baseline.predecessors[j])


def test_infeasible_schedules_are_rejected(example):
    with pytest.raises(ValueError, match="infeasible schedule"):
        build_baseline(example, (0, 0, 3, 0, 2, 4, 10, 12))
