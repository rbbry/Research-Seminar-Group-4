"""Create all tables and figures from the results of an experiment.

    python scripts/analyse.py results/pilot
"""

import argparse
from pathlib import Path

import yaml

from rcpsp.analysis import load_runs, summary_table, wilcoxon_table
from rcpsp.figures import on_time_vs_deadline, reliability_vs_planned_makespan


def analyse(folder: Path) -> None:
    """Read runs.csv in the folder and write the subfolders tables and figures."""
    runs = load_runs(folder / "runs.csv")
    settings = yaml.safe_load((folder / "settings.yaml").read_text(encoding="utf-8"))
    tables = folder / "tables"
    tables.mkdir(exist_ok=True)
    for level in runs["level"].unique():
        table = summary_table(runs, level)
        table.round(4).to_csv(tables / f"summary_{level}.csv")
        print(f"\n{level.capitalize()} variability, averages\n{table.round(3).T.to_string()}")
    tests = wilcoxon_table(runs)
    # Significant digits instead of decimals, so that very small p-values do not become 0.
    tests.to_csv(tables / "wilcoxon.csv", index=False, float_format="%.4g")
    print(f"\nWilcoxon signed-rank tests\n{tests.to_string(index=False, float_format="{:.3g}".format)}")
    if runs["instance"].nunique() < 6:
        print("NOTE: with fewer than 6 instances no two-sided test can reach p < 0.05.")
    reliability_vs_planned_makespan(runs, folder / "figures")
    on_time_vs_deadline(runs, settings["deadline_margin"], folder / "figures")
    print(f"\ntables and figures: {folder}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path, help="for example results/pilot")
    analyse(parser.parse_args().folder)
