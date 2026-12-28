"""Separate streams of random numbers for every purpose."""

from __future__ import annotations

import zlib

import numpy as np

# Training scenarios are for the stochastic optimisation, validation scenarios for choosing
# search settings, test scenarios only for the final comparison. The search itself draws its
# random moves from a fourth stream.
STREAMS = {"training": 0, "test": 1, "validation": 2, "search": 3}


def random_generator(instance_name: str, stream: str, seed: int) -> np.random.Generator:
    """Independent random numbers for each seed, stream and instance.

    The instance enters by name, so results do not depend on the order in which instances run.
    """
    instance_key = zlib.crc32(instance_name.encode())  # turns the name into a fixed number
    sequence = np.random.SeedSequence(seed, spawn_key=(STREAMS[stream], instance_key))
    return np.random.default_rng(sequence)
