# Research Seminar Group 4

Compares deterministic optimisation, stochastic optimisation (SAA) and adjustable
robust optimisation (budget Γ)
for the RCPSP under uncertain activity durations, on PSPLIB J30.

- [CLAUDE.md](CLAUDE.md): project brief, terminology and experimental design
- [METHOD.md](METHOD.md): the three approaches, the simulator and the evaluation in plain words
- [DECISIONS.md](DECISIONS.md): design decisions and what is still open

## Setup

Needs Python 3.11 or newer. On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python scripts/download_data.py
pytest
```

On Windows, replace the first two lines with `py -m venv .venv` and `.venv\Scripts\activate`.

## Run each phase

| Phase | Command | Output in `results/` |
|---|---|---|
| 1 Data and feasibility | `python scripts/download_data.py` | (writes to `data/`) |
| 2 Deterministic optimisation | `python scripts/validate_deterministic.py` (`--all`: 480 instances, 2 minutes) | `deterministic_validation.csv`, `deterministic_validation_all.csv` |
| 3 Scenarios, resource flow, simulator | `pytest tests/test_simulator.py -v` | |
| 4 SAA and adjustable robust optimisation | `python scripts/check_search_effort.py` (3 minutes) | `search_effort.csv` |
| 5 Experiment | `python scripts/run_experiment.py config/pilot.yaml` | `pilot/runs.csv` |
| 5 Tables and figures | `python scripts/analyse.py results/pilot` | `pilot/tables/`, `pilot/figures/` |

Times are for 4 cores. An interrupted experiment continues when the same command is run again.

## Reproduce the pilot

```bash
python scripts/reproduce_pilot.py
```

This repeats the pilot from scratch, including all tables and figures, and compares every value except
the computation time with `results/pilot/`. It was checked on Linux; if another system gives
different schedules, please report it.

## Where every table and figure comes from

| File in `results/<experiment>/` | Content |
|---|---|
| `runs.csv` | One row for each instance, variability level and approach, with all metrics and planned start times |
| `deterministic_schedules.csv` | Schedules that set the deadline and start both searches |
| `settings.yaml` | The settings that were used |
| `tables/summary_<level>.csv` | Averages for each approach |
| `tables/wilcoxon.csv` | Paired Wilcoxon signed-rank tests with Holm correction |
| `figures/reliability_vs_planned_makespan` | On-time probability against planned makespan (PNG and PDF). Nested markers mean equal values; the axes do not start at zero |
| `figures/on_time_probability_vs_deadline` | On-time probability for deadlines of 0% to 100% above the deterministic makespan (PNG and PDF) |

Everything in `tables/` and `figures/` is created by `scripts/analyse.py`. The full experiment uses
`config/full.yaml` instead of `config/pilot.yaml` and takes about 4 minutes on 4 cores.

## Status

All five phases are built. The pilot (`results/pilot/`) and the full experiment (`results/full/`, 48
instances, three variability levels) are done. Points to discuss with the supervisor are in
[DECISIONS.md](DECISIONS.md).
