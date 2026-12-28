import random

import pytest

from rcpsp.feasibility import is_feasible
from rcpsp.instance import Instance, parse_instance
from rcpsp.sgs import activity_list_of, serial_sgs


def random_activity_list(inst: Instance, rng: random.Random) -> list[int]:
    """Repeatedly pick any activity whose predecessors are already in the list."""
    chosen: list[int] = []
    while len(chosen) < inst.n:
        chosen.append(rng.choice([
            j for j in range(inst.n)
            if j not in chosen and all(i in chosen for i in inst.predecessors[j])
        ]))
    return chosen


def test_example(example):
    assert serial_sgs(example, range(8), example.durations) == (0, 0, 3, 0, 2, 7, 10, 12)


def test_list_order_decides_who_gets_the_resource():
    # Three independent jobs, one unit each, two units available.
    inst = Instance("jobs", (0, 3, 2, 2, 0), ((1, 2, 3), (4,), (4,), (4,), ()),
                    ((0,), (1,), (1,), (1,), (0,)), (2,))
    assert serial_sgs(inst, (0, 1, 2, 3, 4), inst.durations) == (0, 0, 0, 2, 4)
    assert serial_sgs(inst, (0, 2, 3, 1, 4), inst.durations) == (0, 2, 0, 0, 5)


def test_random_lists_give_feasible_schedules_that_cannot_be_tightened(data_dir):
    rng = random.Random(1)
    for name in ("j301_1", "j3013_1", "j3048_10"):
        inst = parse_instance(data_dir / "j30" / f"{name}.sm")
        for _ in range(20):
            starts = serial_sgs(inst, random_activity_list(inst, rng), inst.durations)
            assert is_feasible(inst, starts, inst.durations)
            # Using the start order as a new list never delays any activity.
            again = serial_sgs(inst, activity_list_of(starts), inst.durations)
            assert all(new <= old for new, old in zip(again, starts))


def test_invalid_lists_are_rejected(example):
    with pytest.raises(ValueError, match="before one of its predecessors"):
        serial_sgs(example, (0, 2, 1, 3, 4, 5, 6, 7), example.durations)
    with pytest.raises(ValueError, match="exactly once"):
        serial_sgs(example, (0, 1, 1, 3, 4, 5, 6, 7), example.durations)
