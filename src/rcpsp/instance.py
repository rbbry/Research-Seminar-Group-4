"""RCPSP instances and the PSPLIB single-mode (.sm) parser."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Instance:
    """One project. Activities are 0-based; 0 and n-1 are the dummy source and sink."""

    name: str
    durations: tuple[int, ...]
    demands: tuple[tuple[int, ...], ...]  # demands[activity][resource]
    capacities: tuple[int, ...]
    successors: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        n, k = self.n, len(self.capacities)
        if len(self.demands) != n or len(self.successors) != n:
            raise ValueError(f"{self.name}: durations, demands and successors differ in length")
        for j in range(n):
            if len(self.demands[j]) != k:
                raise ValueError(f"{self.name}: activity {j} has {len(self.demands[j])} demands, expected {k}")
            if any(r > c for r, c in zip(self.demands[j], self.capacities)):
                raise ValueError(f"{self.name}: activity {j} needs more than the capacity")
            # PSPLIB numbers activities topologically; this also rules out cycles.
            if any(not j < s < n for s in self.successors[j]):
                raise ValueError(f"{self.name}: activity {j} has an invalid successor")

    @property
    def n(self) -> int:
        return len(self.durations)

    @property
    def predecessors(self) -> tuple[tuple[int, ...], ...]:
        preds: list[list[int]] = [[] for _ in range(self.n)]
        for i, succs in enumerate(self.successors):
            for j in succs:
                preds[j].append(i)
        return tuple(tuple(p) for p in preds)


def parse_sm(path: str | Path) -> Instance:
    """Read a PSPLIB single-mode file."""
    path = Path(path)
    sections: dict[str, list[list[int]]] = {"PRECEDENCE": [], "REQUESTS": [], "RESOURCEAVAIL": []}
    current: str | None = None
    for line in path.read_text().splitlines():
        header = next((s for s in sections if line.startswith(s)), None)
        if header:
            current = header
        elif line.startswith("*"):
            current = None
        elif current and re.fullmatch(r"[\d\s]+", line) and line.strip():
            sections[current].append([int(x) for x in line.split()])

    precedence, requests, avail = sections.values()
    if not precedence or len(precedence) != len(requests) or len(avail) != 1:
        raise ValueError(f"{path}: not a complete PSPLIB .sm file")
    for expected, (prec, req) in enumerate(zip(precedence, requests), start=1):
        if prec[0] != expected or req[0] != expected:
            raise ValueError(f"{path}: activities are not numbered consecutively")
        if prec[1] != 1 or req[1] != 1:
            raise ValueError(f"{path}: multi-mode instances are not supported")
        if len(prec) - 3 != prec[2]:
            raise ValueError(f"{path}: activity {expected} lists the wrong number of successors")
    return Instance(
        name=path.stem,
        durations=tuple(r[2] for r in requests),
        demands=tuple(tuple(r[3:]) for r in requests),
        capacities=tuple(avail[0]),
        successors=tuple(tuple(s - 1 for s in p[3:]) for p in precedence),
    )


def parse_optima(path: str | Path, set_name: str = "j30") -> dict[str, int]:
    """Read the PSPLIB optima file into {instance name: optimal makespan}."""
    optima = {}
    for line in Path(path).read_text().splitlines():
        m = re.match(r"\s*(\d+)\s+(\d+)\s+(\d+)\s+[\d.]+\s*$", line)
        if m:
            parameter, number, makespan = map(int, m.groups())
            optima[f"{set_name}{parameter}_{number}"] = makespan
    return optima


def load_set(directory: str | Path) -> list[Instance]:
    """All .sm instances in a directory, in PSPLIB order (j301_1, j301_2, ..., j3048_10)."""

    def key(p: Path) -> tuple[int, ...]:
        return tuple(int(x) for x in re.findall(r"\d+", p.stem))

    return [parse_sm(p) for p in sorted(Path(directory).glob("*.sm"), key=key)]
