"""Run the experiment: one CSV row for each instance, variability level and approach.

Stage 1 solves the deterministic optimisation once per instance and stores the schedule. It sets
the deadline and is the starting point of both searches. Stage 2 builds the baseline schedule of
every approach and evaluates it on the test scenarios. Every row is saved as soon as it is
finished, so an interrupted experiment continues where it stopped.
"""

from __future__ import annotations

import csv
import os
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import yaml

from .config import ExperimentConfig
from .deterministic import solve_deterministic
from .instance import Instance, parse_instance
from .resource_flow import BaselineSchedule, build_baseline
from .robust import solve_robust, upper_deviations
from .scenarios import generate_scenarios
from .search import SearchResult
from .simulator import simulate
from .stochastic import solve_stochastic

# Deadline margins in percent for the plot of on-time probability against the deadline.
PLOT_MARGINS = tuple(range(0, 101, 5))


@dataclass(frozen=True)
class Run:
    """One row of the results. `gamma` is empty except for the adjustable robust optimisation."""

    instance: str
    level: str
    approach: str  # deterministic, stochastic or robust
    gamma: str = ""


def planned_runs(config: ExperimentConfig) -> list[Run]:
    """All runs of the experiment in a fixed order."""
    approaches = [("deterministic", ""), ("stochastic", "")]
    approaches += [("robust", str(gamma)) for gamma in config.gammas]
    return [Run(i, level, *a) for i in config.instances for level in config.levels for a in approaches]


def solve_instance(data_dir: Path, config: ExperimentConfig, name: str) -> dict:
    """Stage 1: deterministic optimisation of one instance."""
    inst = parse_instance(data_dir / f"{name}.sm")
    result = solve_deterministic(inst, config.deterministic_time_limit_s, config.deterministic_seed)
    return {
        "instance": name,
        "makespan": result.makespan,
        "status": result.status,
        "computation_time_s": round(result.runtime_s, 3),
        "planned_starts": " ".join(map(str, result.starts)),
    }


def build_schedule(
    inst: Instance, start: BaselineSchedule, deadline: float, run: Run, config: ExperimentConfig
) -> tuple[BaselineSchedule, SearchResult | None]:
    """Baseline schedule of one approach. No test scenarios exist in this function."""
    if run.approach == "deterministic":
        return start, None
    if run.approach == "stochastic":
        training = generate_scenarios(
            inst, config.n_training_scenarios, "training", run.level, config.scenario_seed
        )
        found = solve_stochastic(inst, start, training, deadline, config.search_settings)
    else:
        deviations = upper_deviations(inst, run.level, config.high_quantile)
        found = solve_robust(inst, start, deviations, int(run.gamma), config.search_settings)
    return found.baseline, found


def evaluate(baseline: BaselineSchedule, test: np.ndarray, deadline: float) -> dict:
    """All metrics on the test scenarios."""
    result = simulate(baseline, test, deadline)
    return {
        "on_time_probability": float(result.on_time.mean()),
        "expected_tardiness": float(result.tardiness.mean()),
        "planned_makespan": baseline.planned_makespan,
        "expected_makespan": float(result.makespan.mean()),
        "percentile_90_makespan": float(np.percentile(result.makespan, 90)),
        # Average over scenarios and activities, without the two dummies.
        "mean_start_time_deviation": float(result.start_deviations[:, 1:-1].mean()),
    }


def execute_run(data_dir: Path, config: ExperimentConfig, solved: dict, run: Run) -> dict:
    """Stage 2: build the baseline schedule of one approach, then evaluate it."""
    inst = parse_instance(data_dir / f"{run.instance}.sm")
    start = build_baseline(inst, tuple(map(int, solved["planned_starts"].split())))
    deadline = (1 + config.deadline_margin) * start.planned_makespan
    baseline, found = build_schedule(inst, start, deadline, run, config)

    # The test scenarios are created only now, after the baseline schedule is final.
    test = generate_scenarios(inst, config.n_test_scenarios, "test", run.level, config.scenario_seed)
    row = asdict(run) | {"deadline": deadline} | evaluate(baseline, test, deadline)
    row |= {
        "computation_time_s": round(found.runtime_s, 3) if found else solved["computation_time_s"],
        "time_limit_reached": found.time_limit_reached if found else solved["status"] != "OPTIMAL",
        "same_as_deterministic": baseline.starts == start.starts,
        "planned_starts": " ".join(map(str, baseline.starts)),
    }
    for margin in PLOT_MARGINS:
        result = simulate(baseline, test, (1 + margin / 100) * start.planned_makespan)
        row[f"on_time_at_margin_{margin}"] = float(result.on_time.mean())
    return {k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()}


def read_rows(path: Path) -> list[dict]:
    """Complete rows of a CSV file. A row cut off by an interruption is left out."""
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    # The file ends with a line break unless writing the last row was interrupted.
    if rows and not path.read_bytes().endswith(b"\n"):
        rows.pop()
    return rows


def write_rows(path: Path, rows: Iterable[dict]) -> None:
    rows = list(rows)
    with path.open("w", newline="", encoding="utf-8") as file:
        if rows:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def run_missing(
    path: Path, wanted: list, key_of: Callable[[dict], object], task: Callable, workers: int
) -> list[dict]:
    """Run `task` for every wanted item without a row in `path`; save each row at once."""
    finished = {key_of(row): row for row in read_rows(path)}
    missing = [item for item in wanted if item not in finished]
    print(f"{path.name}: {len(wanted) - len(missing)} finished, {len(missing)} to do", flush=True)
    write_rows(path, finished.values())  # removes a row that was cut off
    with ProcessPoolExecutor(workers) as pool:
        futures = {pool.submit(*task(item)): item for item in missing}
        for count, future in enumerate(as_completed(futures), start=1):
            finished[futures[future]] = future.result()
            with path.open("a", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=list(future.result()))
                if file.tell() == 0:
                    writer.writeheader()
                writer.writerow(future.result())
            if count % 20 == 0 or count == len(missing):
                print(f"  {count} of {len(missing)}", flush=True)
    rows = [finished[item] for item in wanted]
    write_rows(path, rows)  # the final file has a fixed order, whatever finished first
    return rows


def run_experiment(
    config: ExperimentConfig, data_dir: Path, results_dir: Path, workers: int | None = None
) -> list[dict]:
    """Run or continue an experiment. Results of different settings are never mixed."""
    workers = workers or os.cpu_count()
    results_dir.mkdir(parents=True, exist_ok=True)
    stored = results_dir / "settings.yaml"
    if stored.exists() and yaml.safe_load(stored.read_text(encoding="utf-8")) != asdict(config):
        raise SystemExit(f"{results_dir} holds results of other settings; delete it or rename it")
    stored.write_text(yaml.safe_dump(asdict(config), sort_keys=False), encoding="utf-8")

    solved = run_missing(
        results_dir / "deterministic_schedules.csv", config.instances,
        lambda row: row["instance"],
        lambda name: (solve_instance, data_dir, config, name), workers,
    )
    by_name = {row["instance"]: row for row in solved}
    rows = run_missing(
        results_dir / "runs.csv", planned_runs(config),
        lambda row: Run(row["instance"], row["level"], row["approach"], row["gamma"]),
        lambda run: (execute_run, data_dir, config, by_name[run.instance], run), workers,
    )
    capped = [r for r in rows if str(r["time_limit_reached"]) == "True"]
    if capped:
        print(f"WARNING: time limit reached in {len(capped)} runs, see column time_limit_reached")
    return rows
