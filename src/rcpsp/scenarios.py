"""Random activity durations with three variability levels (Ballestín, 2007).

    low     U(d - sqrt(d), d + sqrt(d))
    medium  U(0, 2d)
    high    Exp(d)

All three have mean d. Durations are continuous (not rounded).
"""

from __future__ import annotations

import zlib

import numpy as np

from .instance import Instance

_SPLITS = {"train": 0, "test": 1, "validation": 2}


def generate(inst: Instance, n: int, split: str, level: str, seed: int) -> np.ndarray:
    """Durations of shape (n, activities). `split` is "train", "test" or "validation".

    Each split has its own random stream. Settings of the search are chosen on validation
    scenarios, so that the test scenarios are used only for the final comparison. The stream depends on the instance
    name, not on the order in which instances run. The three levels transform the same uniform
    draws, so differences between levels are not caused by different random numbers.
    """
    rng = np.random.default_rng([seed, _SPLITS[split], zlib.crc32(inst.name.encode())])
    u = rng.uniform(size=(n, inst.n))
    d = np.array(inst.durations, dtype=float)
    if level == "low":
        return d + (2 * u - 1) * np.sqrt(d)
    if level == "medium":
        return 2 * d * u
    if level == "high":
        return -d * np.log1p(-u)
    raise ValueError(f"unknown variability level {level!r}")
