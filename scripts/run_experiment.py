"""Run or continue an experiment.

    python scripts/run_experiment.py config/pilot.yaml

Results are written to results/<name of the config file>/. Run the same command again after an
interruption: finished runs are skipped.
"""

import argparse
from pathlib import Path

from rcpsp.config import load_config
from rcpsp.experiment import run_experiment

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("config", type=Path)
    parser.add_argument("--workers", type=int, help="parallel processes (default: all cores)")
    args = parser.parse_args()
    folder = ROOT / "results" / args.config.stem
    run_experiment(load_config(args.config), ROOT / "data" / "j30", folder, args.workers)
    print(f"done: {folder / 'runs.csv'}")


if __name__ == "__main__":
    main()
