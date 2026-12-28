"""Compare deterministic, stochastic (SAA) and robust (Γ) optimisation on the test scenarios.

Uses the first instance of each J30 parameter setting (48). All settings come from config.toml.
Writes results/experiment.csv, one row per instance, level, deadline and approach.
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
from rcpsp.instance import Instance, load_set
from rcpsp.robust import max_deviations, solve_robust
from rcpsp.scenarios import generate
from rcpsp.simulate import evaluate, on_time_ceiling
from rcpsp.stochastic import solve_stochastic

ROOT = Path(__file__).resolve().parents[1]


def run(inst: Instance, cfg: dict) -> list[dict]:
    initial, solver = solve_deterministic(inst, **cfg["solver"])
    sc, effort = cfg["scenarios"], cfg["search"]
    factors = [cfg["evaluation"]["deadline_factor"], *cfg["evaluation"]["extra_deadline_factors"]]
    rows = []
    for level in sc["levels"]:
        training = generate(inst, sc["n_train"], "train", level, sc["seed"])
        test = generate(inst, sc["n_test"], "test", level, sc["seed"])

        # The deterministic and robust baselines do not depend on the deadline.
        fixed = [("deterministic", None, initial, solver.runtime_s)]
        deviations = max_deviations(inst, level, cfg["robust"]["high_quantile"])
        for gamma in cfg["robust"]["gammas"]:
            found, info = solve_robust(inst, initial, deviations, gamma, **effort)
            fixed.append(("robust", gamma, found, info.runtime_s))

        for factor in factors:
            deadline = factor * initial.planned_makespan
            found, info = solve_stochastic(inst, initial, training, deadline, **effort)
            ceiling = on_time_ceiling(inst, test, deadline)
            for approach, gamma, baseline, runtime in [*fixed, ("stochastic", None, found, info.runtime_s)]:
                if violations(inst, baseline.starts, baseline.durations):
                    raise RuntimeError(f"{inst.name}: {approach} baseline is infeasible")
                rows.append({
                    "instance": inst.name, "level": level, "deadline_factor": factor,
                    "approach": approach, "gamma": gamma,
                    **evaluate(baseline, test, deadline),
                    "on_time_ceiling": ceiling, "runtime_s": round(runtime, 3),
                })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="only the first N instances; prints but does not save")
    args = parser.parse_args()
    cfg = tomllib.loads((ROOT / "config.toml").read_text())
    instances = [i for i in load_set(ROOT / "data" / "j30") if i.name.endswith("_1")][: args.limit]
    if not instances:
        raise SystemExit("No instances found. Run scripts/download_data.py first.")
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        results = pd.DataFrame([r for rows in pool.map(partial(run, cfg=cfg), instances) for r in rows])

    results["gamma"] = results["gamma"].astype("Int64")
    label = results["approach"] + results["gamma"].map(lambda g: "" if pd.isna(g) else f" Γ={g}")
    columns = ["planned_makespan", "on_time_probability", "on_time_ceiling", "expected_tardiness",
               "expected_makespan", "p90_makespan", "runtime_s"]
    summary = results.groupby(["deadline_factor", "level", label], sort=False)[columns].mean()
    print(f"{len(instances)} instances, averages:\n{summary.round(3).to_string()}")
    if args.limit is None:
        results.round(4).to_csv(ROOT / "results" / "experiment.csv", index=False)


if __name__ == "__main__":
    main()
