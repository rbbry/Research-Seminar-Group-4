from dataclasses import replace

from rcpsp.deterministic import solve_deterministic
from rcpsp.feasibility import is_feasible
from rcpsp.instance import parse_instance, parse_optima


def test_example_reaches_its_critical_path(example):
    result = solve_deterministic(example)
    assert (result.makespan, result.status, result.lower_bound) == (12, "OPTIMAL", 12)
    assert is_feasible(example, result.starts, example.durations)


def test_resources_are_respected(example):
    # With 3 workers, no two of A, B, C, E and F fit next to each other (each needs at least 2).
    # One after the other they take 3 + 4 + 2 + 3 + 2 = 14 days, so 14 is the minimum. It is
    # reached by C 0-2, A 2-5, B 5-9, E 9-12, F 12-14, with D 2-9 alongside A and B.
    result = solve_deterministic(replace(example, capacities=(3,)))
    assert (result.makespan, result.status) == (14, "OPTIMAL")


def test_published_optima(data_dir):
    optima = parse_optima(data_dir / "j30opt.sm")
    for name in ("j301_1", "j3010_5", "j3022_1", "j3048_10"):
        inst = parse_instance(data_dir / "j30" / f"{name}.sm")
        result = solve_deterministic(inst)
        assert (result.makespan, result.status) == (optima[name], "OPTIMAL")
        assert is_feasible(inst, result.starts, inst.durations)


def test_time_limit_is_reported_as_feasible_not_optimal(data_dir):
    # CP-SAT needs more than a minute to prove the optimum of this instance.
    inst = parse_instance(data_dir / "j30" / "j3029_3.sm")
    optimum = parse_optima(data_dir / "j30opt.sm")["j3029_3"]
    result = solve_deterministic(inst, time_limit_s=1)
    assert result.status == "FEASIBLE"
    assert result.lower_bound <= optimum <= result.makespan
    assert is_feasible(inst, result.starts, inst.durations)


def test_same_seed_gives_the_same_schedule(data_dir):
    inst = parse_instance(data_dir / "j30" / "j3022_1.sm")
    assert solve_deterministic(inst).starts == solve_deterministic(inst).starts
