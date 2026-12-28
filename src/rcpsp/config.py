"""Experiment settings, read from a YAML file."""

from __future__ import annotations

from dataclasses import dataclass, fields
from pathlib import Path

import yaml

from .scenarios import LEVELS
from .search import SearchSettings


@dataclass(frozen=True)
class ExperimentConfig:
    """All settings of an experiment. The files in config/ explain each one."""

    instances: list[str]
    levels: list[str]
    gammas: list[int]
    high_quantile: float
    deadline_margin: float
    n_training_scenarios: int
    n_test_scenarios: int
    scenario_seed: int
    deterministic_time_limit_s: float
    deterministic_seed: int
    search_schedules: int
    search_time_limit_s: float
    search_seed: int

    @property
    def search_settings(self) -> SearchSettings:
        """The same settings for stochastic and adjustable robust optimisation."""
        return SearchSettings(self.search_schedules, self.search_time_limit_s, self.search_seed)


def load_config(path: str | Path) -> ExperimentConfig:
    """Read and check a config file. Missing, unknown or impossible settings are errors."""
    values = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    expected = {f.name for f in fields(ExperimentConfig)}
    if wrong := expected.symmetric_difference(values):
        raise ValueError(f"{path}: missing or unknown settings: {', '.join(sorted(wrong))}")
    if values["instances"] == "one_per_setting":
        values["instances"] = [f"j30{setting}_1" for setting in range(1, 49)]
    config = ExperimentConfig(**values)
    for name in ("instances", "levels", "gammas"):
        entries = getattr(config, name)
        if not isinstance(entries, list) or not entries or len(set(entries)) != len(entries):
            raise ValueError(f"{path}: {name} must be a list without repetitions")
    if unknown := set(config.levels) - set(LEVELS):
        raise ValueError(f"{path}: unknown variability levels: {', '.join(sorted(unknown))}")
    if not 0 < config.high_quantile < 1:
        raise ValueError(f"{path}: high_quantile must lie between 0 and 1")
    return config
