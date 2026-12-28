"""The expected values of the two real instances were copied by hand from the PSPLIB files."""

import re
from dataclasses import replace

import pytest

from rcpsp.instance import load_instances, parse_instance, parse_optima


def test_real_instance_j301_1(data_dir):
    inst = parse_instance(data_dir / "j30" / "j301_1.sm")
    assert inst.n == 32
    assert inst.capacities == (12, 13, 4, 12)
    assert inst.durations == (0, 8, 4, 6, 3, 8, 5, 9, 2, 7, 9, 2, 6, 3, 9, 10,
                              6, 5, 3, 7, 2, 7, 2, 3, 3, 7, 8, 3, 7, 2, 2, 0)
    # Job 2 in the file is activity 1 here: successors 6, 11, 15 become 5, 10, 14.
    assert inst.successors[0] == (1, 2, 3)
    assert inst.successors[1] == (5, 10, 14)
    assert inst.successors[31] == ()
    assert inst.demands[1] == (4, 0, 0, 0)
    assert inst.demands[19] == (0, 10, 0, 0)
    assert inst.predecessors[31] == (28, 29, 30)


def test_real_instance_j3048_10(data_dir):
    inst = parse_instance(data_dir / "j30" / "j3048_10.sm")
    assert inst.n == 32
    assert inst.capacities == (43, 40, 44, 35)
    assert inst.durations == (0, 7, 10, 2, 6, 8, 1, 8, 1, 7, 4, 6, 4, 9, 10, 1,
                              7, 8, 6, 2, 5, 6, 2, 2, 6, 9, 4, 10, 3, 5, 8, 0)
    assert inst.successors[4] == (5, 8, 9)
    assert inst.successors[15] == (16,)
    assert inst.demands[1] == (3, 10, 4, 4)
    assert inst.demands[30] == (9, 4, 4, 9)
    assert inst.predecessors[31] == (28, 29, 30)


def test_all_instances_agree_with_the_totals_stated_in_their_files(data_dir):
    """Each file states its horizon (sum of durations) and critical path length (MPM-Time)."""
    instances = load_instances(data_dir / "j30")
    assert len(instances) == 480
    assert [i.name for i in instances[:2]] == ["j301_1", "j301_2"]
    for inst in instances:
        text = (data_dir / "j30" / f"{inst.name}.sm").read_text()
        assert sum(inst.durations) == int(re.search(r"horizon\s*:\s*(\d+)", text).group(1))
        finish = [0] * inst.n
        for j, preds in enumerate(inst.predecessors):
            finish[j] = max((finish[i] for i in preds), default=0) + inst.durations[j]
        mpm_time = re.search(r"MPM-Time\s*\n\s*(\d+\s+){5}(\d+)", text).group(2)
        assert finish[-1] == int(mpm_time), inst.name


def test_published_optima(data_dir):
    optima = parse_optima(data_dir / "j30opt.sm")
    assert len(optima) == 480
    assert optima["j301_1"] == 43
    assert optima["j301_4"] == 62
    assert optima["j3048_10"] == 54
    assert set(optima) == {i.name for i in load_instances(data_dir / "j30")}


def test_damaged_files_are_rejected(data_dir, tmp_path):
    text = (data_dir / "j30" / "j301_1.sm").read_text()
    damaged = tmp_path / "damaged.sm"
    damaged.write_text(text[: text.index("REQUESTS")])
    with pytest.raises(ValueError, match="not a complete"):
        parse_instance(damaged)
    # Job 2 announces three successors; remove one of them.
    damaged.write_text(re.sub(r"(?m)^(\s+2\s+1\s+3\s+6\s+11)\s+15", r"\1", text))
    with pytest.raises(ValueError, match="wrong number of successors"):
        parse_instance(damaged)
    damaged.write_text("no results here")
    with pytest.raises(ValueError, match="no optimal makespans"):
        parse_optima(damaged)
    with pytest.raises(FileNotFoundError, match="download_data"):
        load_instances(tmp_path / "empty")


def test_impossible_instances_are_rejected(example):
    with pytest.raises(ValueError, match="more than the capacity"):
        replace(example, capacities=(2,))
    with pytest.raises(ValueError, match="invalid successor"):
        replace(example, successors=((1, 3), (2,), (5,), (4,), (2,), (6,), (7,), ()))
    with pytest.raises(ValueError, match="dummy"):
        replace(example, durations=(1, 3, 4, 2, 7, 3, 2, 0))
