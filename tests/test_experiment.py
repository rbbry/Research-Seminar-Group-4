from dataclasses import replace
from pathlib import Path

import pytest

from rcpsp.config import load_config
from rcpsp.experiment import planned_runs, read_rows, run_experiment
from rcpsp.feasibility import is_feasible
from rcpsp.instance import parse_instance

CONFIG = Path(__file__).resolve().parents[1] / "config"


@pytest.fixture
def small():
    """Tiny experiment that takes about a second."""
    return replace(load_config(CONFIG / "pilot.yaml"), instances=["j301_1", "j3022_1"], gammas=[2],
                   n_training_scenarios=20, n_test_scenarios=50, search_schedules=100)


def without_time(rows):
    return [{k: str(v) for k, v in row.items() if k != "computation_time_s"} for row in rows]


def test_config_files():
    pilot, full = load_config(CONFIG / "pilot.yaml"), load_config(CONFIG / "full.yaml")
    assert len(pilot.instances) == 5 and pilot.levels == ["medium"]
    assert len(full.instances) == 48 and full.levels == ["low", "medium", "high"]
    assert len(planned_runs(pilot)) == 5 * 1 * 5
    assert len(planned_runs(full)) == 48 * 3 * 5


def test_wrong_configs_are_rejected(tmp_path):
    text = (CONFIG / "pilot.yaml").read_text(encoding="utf-8")
    path = tmp_path / "wrong.yaml"
    path.write_text(text.replace("search_seed", "sarch_seed"), encoding="utf-8")
    with pytest.raises(ValueError, match="missing or unknown settings: sarch_seed, search_seed"):
        load_config(path)
    path.write_text(text.replace("[medium]", "[extreme]"), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown variability levels"):
        load_config(path)


def test_interrupted_experiment_continues_with_the_same_result(small, data_dir, tmp_path, capsys):
    complete = run_experiment(small, data_dir / "j30", tmp_path / "complete", workers=2)
    run_experiment(small, data_dir / "j30", tmp_path / "interrupted", workers=2)
    # Pretend the power failed while the fifth row was being written.
    path = tmp_path / "interrupted" / "runs.csv"
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    path.write_text("".join(lines[:5]) + lines[5][:60], encoding="utf-8")
    capsys.readouterr()
    run_experiment(small, data_dir / "j30", tmp_path / "interrupted", workers=2)
    assert "runs.csv: 4 finished, 2 to do" in capsys.readouterr().out
    assert without_time(read_rows(path)) == without_time(complete)


def test_results_are_consistent(small, data_dir, tmp_path):
    rows = run_experiment(small, data_dir / "j30", tmp_path, workers=2)
    assert len(rows) == 2 * 3
    for row in rows:
        inst = parse_instance(data_dir / "j30" / f"{row['instance']}.sm")
        starts = tuple(map(int, row["planned_starts"].split()))
        assert is_feasible(inst, starts, inst.durations)
        assert starts[-1] == row["planned_makespan"]
        assert row["on_time_at_margin_10"] == row["on_time_probability"]
        assert row["expected_makespan"] >= row["planned_makespan"]  # railway rule
    # Same deadline for all approaches of an instance.
    assert len({(r["instance"], r["deadline"]) for r in rows}) == 2


def test_different_settings_are_never_mixed(small, data_dir, tmp_path):
    run_experiment(small, data_dir / "j30", tmp_path, workers=2)
    with pytest.raises(SystemExit, match="other settings"):
        run_experiment(replace(small, scenario_seed=1), data_dir / "j30", tmp_path, workers=2)


def test_no_approach_can_see_the_test_scenarios(small, data_dir, tmp_path):
    """More test scenarios must not change any baseline schedule."""
    first = run_experiment(small, data_dir / "j30", tmp_path / "a", workers=2)
    second = run_experiment(replace(small, n_test_scenarios=200), data_dir / "j30", tmp_path / "b", workers=2)
    assert [r["planned_starts"] for r in first] == [r["planned_starts"] for r in second]
    assert [r["expected_makespan"] for r in first] != [r["expected_makespan"] for r in second]
