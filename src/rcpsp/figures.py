"""Figures for the paper and the slides, saved as PNG and PDF."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw into files, no window needed
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import MaxNLocator, PercentFormatter

from .experiment import PLOT_MARGINS

TEXT, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
# One colour for each approach (distinguishable with colour vision deficiency). The Γ values
# share the colour of the robust optimisation and differ in marker and line style.
APPROACH_COLOURS = {"deterministic": "#257de0", "stochastic": "#f47230", "robust": "#00b894"}
# Approaches often give the same schedule and then share a point. Later ones are drawn smaller, so
# that all of them stay visible. The size has no other meaning.
MARKER_SIZES = {"deterministic": 19, "stochastic": 9, "robust": (13, 9, 5.5)}
ROBUST_STYLES = (("^", "-"), ("s", (0, (6, 2))), ("D", (0, (2, 1.5))))

plt.rcParams.update({
    "font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "axes.titlesize": 11,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight",
    "pdf.fonttype": 42,
})


def styles(runs: pd.DataFrame) -> dict[str, dict]:
    """Colour, marker and line style of every approach, the same in all figures."""
    result = {}
    kinds = runs[["label", "approach", "gamma"]].drop_duplicates().sort_values("gamma", na_position="first")
    n_robust = 0
    for label, approach, _ in kinds.itertuples(index=False):
        marker, line, size = "o", "-", MARKER_SIZES[approach]
        if approach == "robust":
            marker, line = ROBUST_STYLES[n_robust % len(ROBUST_STYLES)]
            size = size[n_robust % len(size)]
            n_robust += 1
        result[label] = {"color": APPROACH_COLOURS[approach], "marker": marker, "linestyle": line,
                         "size": size}
    return result


def save(figure: plt.Figure, folder: Path, name: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    figure.savefig(folder / f"{name}.png")
    # Without a creation date the same results always give the same file.
    figure.savefig(folder / f"{name}.pdf", metadata={"CreationDate": None})
    plt.close(figure)


def reliability_vs_planned_makespan(runs: pd.DataFrame, folder: Path) -> None:
    """One point for each approach: averages over the instances, one panel for each level."""
    levels = list(runs["level"].unique())
    figure, axes = plt.subplots(
        1, len(levels), figsize=(max(5.2, 3.4 * len(levels)), 3.6), squeeze=False, layout="constrained"
    )
    for ax, level in zip(axes[0], levels):
        means = runs[runs["level"] == level].groupby("label")[["planned_makespan", "on_time_probability"]].mean()
        for label, style in styles(runs).items():
            x, y = means.loc[label]
            ax.plot(x, y, color=style["color"], marker=style["marker"], markersize=style["size"], linestyle="none",
                    markeredgecolor="white", markeredgewidth=1.5, label=label, clip_on=False)
        ax.margins(0.18)
        ax.xaxis.set_major_locator(MaxNLocator(4, steps=[1, 2, 5, 10]))
        ax.yaxis.set_major_locator(MaxNLocator(5, steps=[1, 2, 5, 10]))
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=1))
        ax.set_title(f"{level.capitalize()} variability", loc="left")
        ax.set_xlabel("Planned makespan (average)")
    axes[0][0].set_ylabel("On-time probability (average)")
    handles, labels = axes[0][0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="outside lower center", ncols=3, labelspacing=0.9, handletextpad=0.8)
    save(figure, folder, "reliability_vs_planned_makespan")


def on_time_vs_deadline(runs: pd.DataFrame, deadline_margin: float, folder: Path) -> None:
    """Top: on-time probability for every deadline. Bottom: difference to deterministic.

    The differences are small compared with the effect of the deadline, hence the second row.
    """
    levels = list(runs["level"].unique())
    columns = [f"on_time_at_margin_{m}" for m in PLOT_MARGINS]
    figure, axes = plt.subplots(
        2, len(levels), figsize=(max(5.6, 3.6 * len(levels)), 5.8), sharex=True, squeeze=False,
        layout="constrained",
    )
    for column, level in enumerate(levels):
        top, bottom = axes[:, column]
        means = runs[runs["level"] == level].groupby("label")[columns].mean()
        for label, style in styles(runs).items():
            line = {"color": style["color"], "linestyle": style["linestyle"], "linewidth": 2,
                    "marker": style["marker"], "markevery": 4, "markersize": 6,
                    "markeredgecolor": "white", "label": label}
            top.plot(PLOT_MARGINS, means.loc[label], **line)
            bottom.plot(PLOT_MARGINS, 100 * (means.loc[label] - means.loc["Deterministic"]), **line)
        for ax in (top, bottom):
            ax.axvline(100 * deadline_margin, color=MUTED, linewidth=1.5, linestyle=(0, (4, 2.7)), zorder=1)
        top.annotate(f"deadline used: +{100 * deadline_margin:.0f}%", (100 * deadline_margin, 0.02),
                     xytext=(5, 0), textcoords="offset points", color=MUTED, fontsize=9)
        top.set_ylim(0, 1.02)
        top.yaxis.set_major_formatter(PercentFormatter(1))
        top.set_title(f"{level.capitalize()} variability", loc="left")
        bottom.xaxis.set_major_formatter(PercentFormatter(100))
        bottom.set_xlabel("Deadline margin on the deterministic makespan")
    axes[0][0].set_ylabel("On-time probability")
    axes[1][0].set_ylabel("Difference to deterministic\n(percentage points)")
    handles, labels = axes[0][0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="outside lower center", ncols=3)
    save(figure, folder, "on_time_probability_vs_deadline")
