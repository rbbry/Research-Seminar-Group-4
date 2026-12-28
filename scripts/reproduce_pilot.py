"""Repeat the pilot from scratch and compare it with the results stored in results/pilot.

    python scripts/reproduce_pilot.py

Downloads the data if needed, writes to results/pilot_reproduced/ and compares all columns
except the computation time.
"""

import shutil
from pathlib import Path

import download_data
from analyse import analyse
from rcpsp.config import load_config
from rcpsp.experiment import read_rows, run_experiment

ROOT = Path(__file__).resolve().parents[1]


def differences(new: list[dict], stored: list[dict]) -> list[str]:
    """Every cell that differs, apart from the computation time."""
    if len(new) != len(stored):
        return [f"{len(new)} rows instead of {len(stored)}"]
    return [
        f"{a['instance']} {a['approach']} {a['gamma']}: {column} is {a[column]}, stored {b[column]}"
        for a, b in zip(new, stored)
        for column in b
        if column != "computation_time_s" and a[column] != b[column]
    ]


def main() -> None:
    if not (ROOT / "data" / "j30").exists():
        download_data.main()
    folder = ROOT / "results" / "pilot_reproduced"
    shutil.rmtree(folder, ignore_errors=True)  # start from zero, never continue an old attempt
    run_experiment(load_config(ROOT / "config" / "pilot.yaml"), ROOT / "data" / "j30", folder)
    analyse(folder)
    new = read_rows(folder / "runs.csv")
    if found := differences(new, read_rows(ROOT / "results" / "pilot" / "runs.csv")):
        raise SystemExit("NOT REPRODUCED:\n" + "\n".join(found))
    print(f"REPRODUCED: all {len(new)} runs equal results/pilot/runs.csv")


if __name__ == "__main__":
    main()
