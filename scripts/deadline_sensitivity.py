"""How much room does the common deadline leave? Supports the choice of deadline_factor.

For several deadlines: the on-time probability of the deterministic optimisation, and the
ceiling that no schedule can exceed. Uses one instance per J30 parameter setting (48).
Writes results/deadline_sensitivity.csv.
"""

import os
import tomllib
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import pandas as pd

from rcpsp.deterministic import solve_deterministic
from rcpsp.instance import Instance, load_set
from rcpsp.scenarios import generate
from rcpsp.simulate import evaluate, on_time_ceiling

ROOT = Path(__file__).resolve().parents[1]
FACTORS = (1.0, 1.1, 1.2, 1.3, 1.5, 1.75, 2.0)


def run(inst: Instance, cfg: dict) -> list[dict]:
    baseline, _ = solve_deterministic(inst, **cfg["solver"])
    sc = cfg["scenarios"]
    rows = []
    for level in sc["levels"]:
        test = generate(inst, sc["n_test"], "test", level, sc["seed"])
        for factor in FACTORS:
            deadline = factor * baseline.planned_makespan
            rows.append({
                "instance": inst.name,
                "level": level,
                "deadline_factor": factor,
                "deterministic": evaluate(baseline, test, deadline)["on_time_probability"],
                "ceiling": on_time_ceiling(inst, test, deadline),
            })
    return rows


def main() -> None:
    cfg = tomllib.loads((ROOT / "config.toml").read_text())
    instances = [i for i in load_set(ROOT / "data" / "j30") if i.name.endswith("_1")]
    if not instances:
        raise SystemExit("No instances found. Run scripts/download_data.py first.")
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        rows = [row for rows in pool.map(partial(run, cfg=cfg), instances) for row in rows]
    table = pd.DataFrame(rows).pivot_table(
        index="deadline_factor", columns="level", values=["deterministic", "ceiling"]
    )[["deterministic", "ceiling"]].reindex(columns=cfg["scenarios"]["levels"], level=1)
    print(table.round(2).to_string())
    pd.DataFrame(rows).to_csv(ROOT / "results" / "deadline_sensitivity.csv", index=False)


if __name__ == "__main__":
    main()
