"""Are 5,000 schedules and 500 training scenarios enough? Do the Γ values make a difference?

    python scripts/check_search_effort.py      about 3 minutes on 4 cores

Uses 10 instances, medium and high variability. Results are measured on validation scenarios.
The test scenarios are not touched, because settings may be chosen from this outcome.
"""

import csv
import os
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from rcpsp.deterministic import solve_deterministic
from rcpsp.instance import Instance, load_instances
from rcpsp.resource_flow import BaselineSchedule, build_baseline
from rcpsp.robust import solve_robust, upper_deviations
from rcpsp.scenarios import generate_scenarios
from rcpsp.search import SearchResult, SearchSettings
from rcpsp.simulator import simulate
from rcpsp.stochastic import solve_stochastic

ROOT = Path(__file__).resolve().parents[1]
SCENARIO_SEED = 2026
DEADLINE_MARGIN = 0.10
# (number of schedules, number of training scenarios) and (number of schedules, Γ)
STOCHASTIC_CASES = ((1000, 500), (5000, 500), (20000, 500), (5000, 100))
ROBUST_CASES = ((1000, 5), (5000, 5), (20000, 5), (5000, 2), (5000, 10))


def check(inst: Instance) -> list[dict]:
    """All cases for one instance."""
    start = build_baseline(inst, solve_deterministic(inst).starts)
    deadline = (1 + DEADLINE_MARGIN) * start.planned_makespan
    rows = []
    for level in ("medium", "high"):
        validation = generate_scenarios(inst, 1000, "validation", level, SCENARIO_SEED)

        def add(case: str, baseline: BaselineSchedule, found: SearchResult | None) -> None:
            result = simulate(baseline, validation, deadline)
            objective = "" if found is None else abs(round(found.score[0], 4))
            rows.append({
                "level": level, "case": case, "instance": inst.name,
                "objective": objective,  # training on-time probability or worst-case makespan
                "on_time_probability": result.on_time.mean(),
                "expected_tardiness": round(result.tardiness.mean(), 4),
                "planned_makespan": baseline.planned_makespan,
                "differs_from_deterministic": int(baseline.starts != start.starts),
                "runtime_s": 0 if found is None else round(found.runtime_s, 2),
            })

        add("deterministic", start, None)
        for n_schedules, n_training in STOCHASTIC_CASES:
            training = generate_scenarios(inst, n_training, "training", level, SCENARIO_SEED)
            found = solve_stochastic(inst, start, training, deadline, SearchSettings(n_schedules))
            add(f"SAA, {n_schedules} schedules, {n_training} training", found.baseline, found)
        deviations = upper_deviations(inst, level, 0.9)
        for n_schedules, gamma in ROBUST_CASES:
            found = solve_robust(inst, start, deviations, gamma, SearchSettings(n_schedules))
            add(f"Γ = {gamma}, {n_schedules} schedules", found.baseline, found)
    return rows


def main() -> None:
    # Every 50th of the 480 instances, so 10 different parameter settings.
    instances = load_instances(ROOT / "data" / "j30")[::50]
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        rows = [row for result in pool.map(check, instances) for row in result]

    path = ROOT / "results" / "search_effort.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    groups = defaultdict(list)
    for row in rows:
        groups[row["level"], row["case"]].append(row)
    columns = ("objective", "on_time_probability", "expected_tardiness", "planned_makespan",
               "differs_from_deterministic", "runtime_s")
    headings = ("objective", "on time", "tardiness", "planned", "differs", "runtime")
    print(f"averages over {len(instances)} instances; differs = share of instances whose schedule")
    print("is not the deterministic one")
    print(f"{'level':8}{'case':36}" + "".join(f"{h:>12}" for h in headings))
    for (level, case), group in groups.items():
        means = [sum(float(r[c] or 0) for r in group) / len(group) for c in columns]
        print(f"{level:8}{case:36}" + "".join(f"{m:12.3f}" for m in means))


if __name__ == "__main__":
    main()
