"""Shared test data."""

from pathlib import Path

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
