"""Solve J30 deterministically, check against the known optima, and simulate the schedules.

Writes results/deterministic_j30.csv (one row per instance) and
results/deterministic_simulation.csv (one row per instance and variability level).
"""

import argparse
import os
import tomllib
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import pandas as pd

from rcpsp.baseline import violations
from rcpsp.deterministic import solve_deterministic
from rcpsp.instance import Instance, load_set, parse_optima
from rcpsp.scenarios import generate
from rcpsp.simulate import evaluate, on_time_ceiling

ROOT = Path(__file__).resolve().parents[1]


def run(inst: Instance, cfg: dict) -> tuple[dict, list[dict]]:
    baseline, info = solve_deterministic(inst, **cfg["solver"])
    solved = {
        "instance": inst.name,
        "makespan": baseline.planned_makespan,
        "status": info.status,
        "lower_bound": info.lower_bound,
        "runtime_s": round(info.runtime_s, 3),
        "violations": len(violations(inst, baseline.starts, baseline.durations)),
    }
    sc = cfg["scenarios"]
    deadline = cfg["evaluation"]["deadline_factor"] * baseline.planned_makespan
    simulated = []
    for level in sc["levels"]:
        test = generate(inst, sc["n_test"], "test", level, sc["seed"])
        simulated.append({
            "instance": inst.name,
            "approach": "deterministic",
            "level": level,
            **evaluate(baseline, test, deadline),
            "on_time_ceiling": on_time_ceiling(inst, test, deadline),
        })
    return solved, simulated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="only the first N instances; prints but does not save")
    args = parser.parse_args()
    cfg = tomllib.loads((ROOT / "config.toml").read_text())
    instances = load_set(ROOT / "data" / "j30")[: args.limit]
    if not instances:
        raise SystemExit("No instances found. Run scripts/download_data.py first.")

    with ProcessPoolExecutor(os.cpu_count()) as pool:
        output = list(pool.map(partial(run, cfg=cfg), instances))
    solved = pd.DataFrame([s for s, _ in output])
    solved.insert(2, "known_optimum", solved["instance"].map(parse_optima(ROOT / "data" / "j30opt.sm")))
    simulated = pd.DataFrame([row for _, rows in output for row in rows])

    print(f"instances:             {len(solved)}")
    print(f"proven optimal:        {(solved.status == 'OPTIMAL').sum()}")
    print(f"equal to known optima: {(solved.makespan == solved.known_optimum).sum()}")
    print(f"infeasible schedules:  {(solved.violations > 0).sum()}")
    print(f"runtime mean / max:    {solved.runtime_s.mean():.2f} s / {solved.runtime_s.max():.2f} s\n")
    print(simulated.groupby("level", sort=False).mean(numeric_only=True).round(3).T.to_string())
    if args.limit is None:
        (ROOT / "results").mkdir(exist_ok=True)
        solved.to_csv(ROOT / "results" / "deterministic_j30.csv", index=False)
        simulated.round(4).to_csv(ROOT / "results" / "deterministic_simulation.csv", index=False)


if __name__ == "__main__":
    main()
