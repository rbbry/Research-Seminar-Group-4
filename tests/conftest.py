"""Shared test data."""

from pathlib import Path

import numpy as np
import pytest

from rcpsp.instance import Instance

DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture(scope="session")
def data_dir() -> Path:
    """Folder with the real PSPLIB files. The tests fail, not skip, if it is missing."""
    if not (DATA / "j30").exists():
        pytest.fail("PSPLIB data is missing: run python scripts/download_data.py")
    return DATA


@pytest.fixture
def example() -> Instance:
    """Hand-made example: 4 workers, A-B-E-F and C-D-F; activities 1 to 6 are A to F."""
    return Instance(
        name="example",
        durations=(0, 3, 4, 2, 7, 3, 2, 0),
        successors=((1, 3), (2,), (5,), (4,), (6,), (6,), (7,), ()),
        demands=((0,), (2,), (2,), (2,), (1,), (3,), (2,), (0,)),
        capacities=(4,),
    )


def make_random_instance(n: int, seed: int) -> Instance:
    """Small artificial project for tests that need many different or tiny instances."""
    rng = np.random.default_rng(seed)
    capacities = (6, 5)
    successors = [set() for _ in range(n)]
    for i in range(1, n - 1):
        successors[0].add(i)
        successors[i] = {n - 1} | {j for j in range(i + 1, n - 1) if rng.random() < 0.15}
    demands = [tuple(int(rng.integers(0, c + 1)) for c in capacities) for _ in range(n - 2)]
    return Instance(
        name=f"random_{n}_{seed}",
        durations=(0, *(int(d) for d in rng.integers(1, 9, n - 2)), 0),
        successors=tuple(tuple(sorted(s)) for s in successors),
        demands=((0, 0), *demands, (0, 0)),
        capacities=capacities,
    )


@pytest.fixture
def random_instance():
    return make_random_instance
