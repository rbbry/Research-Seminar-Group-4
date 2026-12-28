# Research Seminar Group 4

Deterministic, stochastic (SAA) and robust (Γ) optimisation for the RCPSP under uncertain activity
durations, compared on PSPLIB J30. The research question and design are in [CLAUDE.md](CLAUDE.md);
what is still to be decided is in [docs/decisions.md](docs/decisions.md).

## Setup

Needs Python 3.11 or newer. On macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python scripts/download_data.py
pytest
```

On Windows, replace the first two lines with `py -m venv .venv` and `.venv\Scripts\activate`.

## Run

```bash
python scripts/run_deterministic.py --limit 20   # quick look
python scripts/run_deterministic.py              # all 480 instances, about 2 minutes
python scripts/deadline_sensitivity.py           # how much room the deadline leaves
python scripts/search_effort.py                  # how much search effort is enough
python scripts/run_experiment.py --limit 4       # all three approaches, quick look
python scripts/run_experiment.py                 # all three approaches, 48 instances
```

Settings are in `config.toml`; results are written to `results/`.

## Where things are

Letters refer to the implementation plan in CLAUDE.md.

| Step | File | Status |
|---|---|---|
| A. Parser, feasibility checks | `src/rcpsp/instance.py`, `src/rcpsp/baseline.py` | done |
| B. Deterministic optimisation | `src/rcpsp/deterministic.py` | done, matches all 480 published optima |
| C. Scenario generator | `src/rcpsp/scenarios.py` | done |
| D. Simulator and metrics | `src/rcpsp/simulate.py` | done |
| E. Stochastic optimisation (SAA) | `src/rcpsp/search.py`, `src/rcpsp/stochastic.py` | done |
| F. Robust optimisation (Γ) | `src/rcpsp/search.py`, `src/rcpsp/robust.py` | done (no exact MILP) |
| G. Experiment runner | `scripts/run_experiment.py` | works, pilot run in progress |
| G. Plots and paired tests | | open |

E and F use the same genetic algorithm (`search.py`) and differ only in how a schedule is scored.
