"""Compare the deterministic optimisation with the published J30 optima.

    python scripts/validate_deterministic.py          first 20 instances
    python scripts/validate_deterministic.py --all    all 480 instances (about 2 minutes)

Every mismatch is reported. The script ends with an error if a schedule is infeasible or if a
makespan that the solver proved optimal differs from the published optimum.
"""

import argparse
import csv
import os
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

from rcpsp.deterministic import solve_deterministic
from rcpsp.feasibility import is_feasible
from rcpsp.instance import Instance, load_instances, parse_optima

ROOT = Path(__file__).resolve().parents[1]


def validate(inst: Instance, optima: dict[str, int], time_limit_s: float) -> dict:
    """Solve one instance and compare it with its published optimum."""
    result = solve_deterministic(inst, time_limit_s)
    return {
        "instance": inst.name,
        "makespan": result.makespan,
        "published_optimum": optima[inst.name],
        "match": result.makespan == optima[inst.name],
        "status": result.status,
        "lower_bound": result.lower_bound,
        "feasible": is_feasible(inst, result.starts, inst.durations),
        "runtime_s": round(result.runtime_s, 3),
    }


def is_error(row: dict) -> bool:
    """True if the row shows a mistake in the model, not just a time limit that was too short."""
    wrong_optimum = row["status"] == "OPTIMAL" and not row["match"]
    impossible = row["makespan"] < row["published_optimum"]
    return wrong_optimum or impossible or not row["feasible"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--all", action="store_true", help="all 480 instances, not only 20")
    parser.add_argument("--time-limit", type=float, default=60, help="seconds per instance")
    args = parser.parse_args()

    instances = load_instances(ROOT / "data" / "j30")
    if not args.all:
        instances = instances[:20]
    optima = parse_optima(ROOT / "data" / "j30opt.sm")
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        rows = list(pool.map(partial(validate, optima=optima, time_limit_s=args.time_limit), instances))

    name = "deterministic_validation_all.csv" if args.all else "deterministic_validation.csv"
    path = ROOT / "results" / name
    path.parent.mkdir(exist_ok=True)
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"instances:                 {len(rows)}")
    print(f"equal to published optima: {sum(r['match'] for r in rows)}")
    print(f"proven optimal by CP-SAT:  {sum(r['status'] == 'OPTIMAL' for r in rows)}")
    print(f"feasible schedules:        {sum(r['feasible'] for r in rows)}")
    print(f"longest runtime:           {max(r['runtime_s'] for r in rows)} s")
    for r in rows:
        if not r["match"]:
            print(f"MISMATCH {r['instance']}: {r['makespan']}, published {r['published_optimum']} ({r['status']})")
        elif r["status"] != "OPTIMAL":
            print(f"NOT PROVEN {r['instance']}: {r['makespan']} equals the published optimum")
    if errors := [r["instance"] for r in rows if is_error(r)]:
        raise SystemExit(f"ERROR, do not continue: {', '.join(errors)}")


if __name__ == "__main__":
    main()
