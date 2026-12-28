"""How many schedules and training scenarios does the search need?

Runs SAA and Γ with increasing effort on 10 instances and reports training and validation results.
The test scenarios are not used, because these settings are chosen from the outcome.
Writes results/search_effort.csv.
"""

import os
import tomllib
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import pandas as pd

from rcpsp.deterministic import solve_deterministic
from rcpsp.instance import Instance, load_set
from rcpsp.robust import max_deviations, solve_robust
from rcpsp.scenarios import generate
from rcpsp.simulate import evaluate
from rcpsp.stochastic import solve_stochastic

ROOT = Path(__file__).resolve().parents[1]
EFFORTS = (1000, 5000, 20000)
TRAINING_SIZES = (100, 500)
GAMMA = 5


def run(inst: Instance, cfg: dict) -> list[dict]:
    initial, _ = solve_deterministic(inst, **cfg["solver"])
    deadline = cfg["evaluation"]["deadline_factor"] * initial.planned_makespan
    sc, seed = cfg["scenarios"], cfg["search"]["seed"]
    rows = []
    for level in ("medium", "high"):
        validation = generate(inst, sc["n_test"], "validation", level, sc["seed"])
        deviations = max_deviations(inst, level, cfg["robust"]["high_quantile"])
        for effort in EFFORTS:
            for n_train in TRAINING_SIZES:
                training = generate(inst, n_train, "train", level, sc["seed"])
                found, info = solve_stochastic(inst, initial, training, deadline, effort, seed)
                rows.append({"approach": "stochastic", "n_train": n_train, "training_result": -info.score[0],
                             "validation_on_time": evaluate(found, validation, deadline)["on_time_probability"]})
                rows[-1] |= {"instance": inst.name, "level": level, "n_schedules": effort, "runtime_s": info.runtime_s}
            found, info = solve_robust(inst, initial, deviations, GAMMA, effort, seed)
            rows.append({"approach": "robust", "n_train": 0, "training_result": info.score[0],
                         "validation_on_time": evaluate(found, validation, deadline)["on_time_probability"]})
            rows[-1] |= {"instance": inst.name, "level": level, "n_schedules": effort, "runtime_s": info.runtime_s}
    return rows


def main() -> None:
    cfg = tomllib.loads((ROOT / "config.toml").read_text())
    instances = [i for i in load_set(ROOT / "data" / "j30") if i.name.endswith("_1")][::5]
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        results = pd.DataFrame([r for rows in pool.map(partial(run, cfg=cfg), instances) for r in rows])
    keys = ["approach", "level", "n_train", "n_schedules"]
    print("training_result: on-time probability (stochastic) or worst-case makespan (robust)")
    print(results.groupby(keys)[["training_result", "validation_on_time", "runtime_s"]].mean().round(3).to_string())
    results[["instance", *keys, "training_result", "validation_on_time", "runtime_s"]].to_csv(
        ROOT / "results" / "search_effort.csv", index=False)


if __name__ == "__main__":
    main()
