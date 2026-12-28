# Research Seminar Group 4

Compares deterministic optimisation, stochastic optimisation (SAA) and robust optimisation (budget Γ)
for the RCPSP under uncertain activity durations, on PSPLIB J30.

- [CLAUDE.md](CLAUDE.md): project brief, terminology and experimental design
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

## Run

```bash
python scripts/validate_deterministic.py         # first 20 instances against the published optima
python scripts/validate_deterministic.py --all   # all 480 instances, about 2 minutes
python scripts/check_search_effort.py            # search settings, on validation scenarios only
```

Results are written to `results/`.

## Status

| Phase | Content | Status |
|---|---|---|
| 1 | Data and feasibility: `instance.py`, `feasibility.py` | done |
| 2 | Deterministic optimisation: `sgs.py`, `deterministic.py` | done |
| 3 | Scenarios, resource flow, simulator: `scenarios.py`, `resource_flow.py`, `simulator.py` | done |
| 4 | Stochastic optimisation (SAA) and robust optimisation (budget Γ): `search.py`, `stochastic.py`, `robust.py` | done |
| 5 | Experiment runner and evaluation | next |

An earlier draft of phases 2 to 5 is in the git history (commit `2928042`).
