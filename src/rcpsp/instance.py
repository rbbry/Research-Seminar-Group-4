"""RCPSP instances and the parsers for the PSPLIB J30 files."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Instance:
    """One project.

    Activities are numbered from 0, so PSPLIB job 1 is activity 0. The first and the last
    activity are the dummy start and end: they take no time and use no resources.
    """

    name: str
    durations: tuple[int, ...]  # nominal durations
    successors: tuple[tuple[int, ...], ...]
    demands: tuple[tuple[int, ...], ...]  # demands[activity][resource]
    capacities: tuple[int, ...]  # units available of each renewable resource

    def __post_init__(self) -> None:
        """Reject data that no schedule could satisfy or that was read incorrectly."""
        n, n_resources = self.n, len(self.capacities)
        if len(self.demands) != n or len(self.successors) != n:
            raise ValueError(f"{self.name}: durations, successors and demands differ in length")
        for j in range(n):
            if len(self.demands[j]) != n_resources:
                raise ValueError(f"{self.name}: activity {j} needs {n_resources} resource demands")
            if any(need > cap for need, cap in zip(self.demands[j], self.capacities)):
                raise ValueError(f"{self.name}: activity {j} needs more than the capacity")
            # In PSPLIB every successor has a higher number. This also rules out cycles.
            if any(not j < s < n for s in self.successors[j]):
                raise ValueError(f"{self.name}: activity {j} has an invalid successor")
        for dummy in (0, n - 1):
            if self.durations[dummy] or any(self.demands[dummy]):
                raise ValueError(f"{self.name}: dummy activity {dummy} must be empty")

    @property
    def n(self) -> int:
        """Number of activities including the two dummies."""
        return len(self.durations)

    @property
    def predecessors(self) -> tuple[tuple[int, ...], ...]:
        """Direct predecessors of every activity."""
        preds: list[list[int]] = [[] for _ in range(self.n)]
        for i, succs in enumerate(self.successors):
            for j in succs:
                preds[j].append(i)
        return tuple(tuple(p) for p in preds)


def _read_tables(path: Path) -> dict[str, list[list[int]]]:
    """The rows of numbers below each section heading that the RCPSP needs."""
    tables: dict[str, list[list[int]]] = {"PRECEDENCE": [], "REQUESTS": [], "RESOURCEAVAIL": []}
    current: str | None = None
    for line in path.read_text().splitlines():
        heading = next((name for name in tables if line.startswith(name)), None)
        if heading:
            current = heading
        elif line.startswith("*"):  # a line of stars ends a section
            current = None
        elif current and re.fullmatch(r"\s*\d[\d\s]*", line):  # skips column titles
            tables[current].append([int(x) for x in line.split()])
    return tables


def parse_instance(path: str | Path) -> Instance:
    """Read one PSPLIB single-mode file (.sm)."""
    path = Path(path)
    precedence, requests, capacities = _read_tables(path).values()
    if not precedence or len(precedence) != len(requests) or len(capacities) != 1:
        raise ValueError(f"{path}: not a complete PSPLIB .sm file")
    # Precedence row: job, modes, number of successors, successors...
    # Request row:    job, mode, duration, demand per resource...
    for job, (prec, req) in enumerate(zip(precedence, requests), start=1):
        if prec[0] != job or req[0] != job:
            raise ValueError(f"{path}: jobs are not numbered consecutively")
        if prec[1] != 1 or req[1] != 1:
            raise ValueError(f"{path}: only single-mode instances are supported")
        if len(prec[3:]) != prec[2]:
            raise ValueError(f"{path}: job {job} lists the wrong number of successors")
    return Instance(
        name=path.stem,
        durations=tuple(req[2] for req in requests),
        successors=tuple(tuple(s - 1 for s in prec[3:]) for prec in precedence),
        demands=tuple(tuple(req[3:]) for req in requests),
        capacities=tuple(capacities[0]),
    )


def load_instances(directory: str | Path) -> list[Instance]:
    """All .sm files of a directory in PSPLIB order: j301_1, j301_2, ..., j3048_10."""

    def psplib_order(path: Path) -> list[int]:
        return [int(x) for x in re.findall(r"\d+", path.stem)]

    paths = sorted(Path(directory).glob("*.sm"), key=psplib_order)
    if not paths:
        raise FileNotFoundError(f"no .sm files in {directory}; run scripts/download_data.py")
    return [parse_instance(p) for p in paths]


def parse_optima(path: str | Path) -> dict[str, int]:
    """Read the published J30 optima as {instance name: optimal makespan}."""
    optima = {}
    for line in Path(path).read_text().splitlines():
        # Result row: parameter setting, instance number, makespan, CPU time.
        row = re.fullmatch(r"\s*(\d+)\s+(\d+)\s+(\d+)\s+\d+\.\d+\s*", line)
        if row:
            parameter, number, makespan = map(int, row.groups())
            optima[f"j30{parameter}_{number}"] = makespan
    if not optima:
        raise ValueError(f"{path}: no optimal makespans found")
    return optima
