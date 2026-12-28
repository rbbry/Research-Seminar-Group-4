"""Summary tables and paired Wilcoxon signed-rank tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

METRICS = {
    "on_time_probability": "On-time probability",
    "expected_tardiness": "Expected tardiness",
    "planned_makespan": "Planned makespan",
    "expected_makespan": "Expected makespan",
    "percentile_90_makespan": "90th percentile makespan",
    "mean_start_time_deviation": "Mean start-time deviation",
    "computation_time_s": "Computation time (s)",
}
TESTED = tuple(m for m in METRICS if m != "computation_time_s")  # every measure of schedule quality


def load_runs(path: str | Path) -> pd.DataFrame:
    """Results with one readable label for each approach."""
    runs = pd.read_csv(path, dtype={"gamma": "Int64"})
    names = {
        "deterministic": "Deterministic",
        "stochastic": "Stochastic (SAA)",
        "robust": "Adjustable robust",
    }
    runs["label"] = [
        names[a] + ("" if pd.isna(g) else f" (Γ = {g})") for a, g in zip(runs["approach"], runs["gamma"])
    ]
    return runs


def summary_table(runs: pd.DataFrame, level: str) -> pd.DataFrame:
    """Average of every metric over the instances, one row for each approach."""
    rows = runs[runs["level"] == level]
    groups = rows.groupby("label", sort=False)
    table = groups[list(METRICS)].mean().rename(columns=METRICS)
    table["Same schedule as deterministic"] = groups["same_as_deterministic"].sum()
    table["Instances"] = groups.size()
    return table.rename_axis("Approach")


def holm(p_values: list[float]) -> list[float]:
    """Holm correction: keeps the risk of any false positive below the chosen level.

    The smallest p-value is multiplied by the number of tests, the next by one less, and so on.
    """
    order = np.argsort(p_values)
    adjusted = np.empty(len(p_values))
    largest = 0.0
    for rank, index in enumerate(order):
        largest = max(largest, min(1.0, (len(p_values) - rank) * p_values[index]))
        adjusted[index] = largest
    return adjusted.tolist()


def paired_test(first: pd.Series, second: pd.Series) -> dict:
    """Two-sided Wilcoxon signed-rank test over the instances that both series share."""
    difference = (first - second).round(6)  # rounding, so that equal differences stay equal
    nonzero = difference[difference != 0]  # the test ignores instances without a difference
    return {
        "Mean difference": difference.mean(),
        "Instances": len(difference),
        "Instances that differ": len(nonzero),
        "p": float(wilcoxon(nonzero).pvalue) if len(nonzero) else 1.0,
    }


def wilcoxon_table(runs: pd.DataFrame) -> pd.DataFrame:
    """Every approach against the deterministic one, and SAA against every Γ.

    The Holm correction covers all comparisons of the same metric and variability level.
    """
    tables = []
    for level in runs["level"].unique():
        for metric in TESTED:
            wide = runs[runs["level"] == level].pivot(index="instance", columns="label", values=metric)
            robust = [c for c in wide if c.startswith("Adjustable robust")]
            robust.sort(key=lambda label: int(label.split("= ")[1].rstrip(")")))
            pairs = [("Stochastic (SAA)", "Deterministic")]
            pairs += [(r, "Deterministic") for r in robust]
            pairs += [("Stochastic (SAA)", r) for r in robust]
            table = pd.DataFrame([
                {"Level": level, "Metric": METRICS[metric], "First": a, "Second": b,
                 **paired_test(wide[a], wide[b])}
                for a, b in pairs
            ])
            table["p (Holm)"] = holm(table["p"].tolist())
            tables.append(table)
    return pd.concat(tables, ignore_index=True)
