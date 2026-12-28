"""Random activity durations for three variability levels (Ballestín, 2007).

    low     U(d - sqrt(d), d + sqrt(d))
    medium  U(0, 2d)
    high    Exp(d)

The mean is the nominal duration d at every level. Durations are continuous, not rounded.
"""

from __future__ import annotations

import zlib

import numpy as np

from .instance import Instance

LEVELS = ("low", "medium", "high")
# Each purpose has its own stream of random numbers. Training scenarios are for the stochastic
# optimisation, validation scenarios for choosing search settings, test scenarios only for the
# final comparison.
STREAMS = {"training": 0, "test": 1, "validation": 2}


def random_generator(inst: Instance, stream: str, seed: int) -> np.random.Generator:
    """Independent random numbers for each seed, stream and instance.

    The instance enters by name, so results do not depend on the order in which instances run.
    """
    instance_key = zlib.crc32(inst.name.encode())  # turns the name into a fixed number
    sequence = np.random.SeedSequence(seed, spawn_key=(STREAMS[stream], instance_key))
    return np.random.default_rng(sequence)


def durations_from_uniform(nominal: np.ndarray, u: np.ndarray, level: str) -> np.ndarray:
    """Turn uniform random numbers in [0, 1) into durations (inverse transform method)."""
    if level == "low":
        return nominal + (2 * u - 1) * np.sqrt(nominal)
    if level == "medium":
        return 2 * nominal * u
    if level == "high":
        return -nominal * np.log1p(-u)  # log1p(-u) = log(1 - u)
    raise ValueError(f"unknown variability level {level!r}, expected one of {LEVELS}")


def generate_scenarios(
    inst: Instance, n_scenarios: int, stream: str, level: str, seed: int
) -> np.ndarray:
    """Durations with one row per scenario and one column per activity.

    The three levels use the same uniform numbers. An activity that is long at one level is
    therefore long at the others too, and levels do not differ by chance.
    """
    u = random_generator(inst, stream, seed).uniform(size=(n_scenarios, inst.n))
    # Dummy activities have nominal duration 0 and stay 0 at every level.
    return durations_from_uniform(np.array(inst.durations, dtype=float), u, level)
