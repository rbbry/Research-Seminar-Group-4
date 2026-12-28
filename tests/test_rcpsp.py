from itertools import combinations, permutations
from pathlib import Path

import numpy as np
import pytest

from rcpsp.baseline import build_baseline, serial_sgs, violations
from rcpsp.deterministic import solve_deterministic
from rcpsp.instance import Instance, load_set, parse_optima, parse_sm
from rcpsp.scenarios import generate
from rcpsp.robust import max_deviations, solve_robust, worst_case_makespan
from rcpsp.search import crossover, move_one, mutate, random_list
from rcpsp.stochastic import saa_score, solve_stochastic
from rcpsp.simulate import evaluate, on_time_ceiling, simulate

DATA = Path(__file__).resolve().parents[1] / "data"
needs_data = pytest.mark.skipif(not (DATA / "j30").exists(), reason="run scripts/download_data.py")

# Three parallel jobs (3, 2, 2 periods, 1 unit each), capacity 2: optimum is 4.
TOY = Instance("toy", (0, 3, 2, 2, 0), ((0,), (1,), (1,), (1,), (0,)), (2,), ((1, 2, 3), (4,), (4,), (4,), ()))


def random_instance(rng: np.random.Generator, n: int = 12) -> Instance:
    caps = (6, 5)
    dur = [0, *rng.integers(1, 9, n - 2), 0]
    dem = [(0, 0), *[tuple(int(rng.integers(0, c + 1)) for c in caps) for _ in range(n - 2)], (0, 0)]
    succ = [set() for _ in range(n)]
    for i in range(1, n - 1):
        succ[0].add(i)
        succ[i].add(n - 1)
        succ[i] |= {j for j in range(i + 1, n - 1) if rng.random() < 0.15}
    return Instance("random", tuple(map(int, dur)), tuple(dem), caps, tuple(tuple(sorted(s)) for s in succ))


def test_solver_finds_toy_optimum():
    baseline, info = solve_deterministic(TOY)
    assert (baseline.planned_makespan, info.status) == (4, "OPTIMAL")


def test_violations_detects_errors():
    assert any("resource" in v for v in violations(TOY, (0, 0, 0, 0, 3), TOY.durations))
    assert any("before 1 ends" in v for v in violations(TOY, (0, 0, 0, 2, 2), TOY.durations))
    with pytest.raises(ValueError, match="infeasible"):
        build_baseline(TOY, (0, 0, 0, 0, 3), TOY.durations)


def test_serial_sgs():
    assert serial_sgs(TOY, (0, 2, 3, 1, 4), TOY.durations) == (0, 2, 0, 0, 5)
    with pytest.raises(ValueError, match="before one of its predecessors"):
        serial_sgs(TOY, (1, 0, 2, 3, 4), TOY.durations)


def test_execution_follows_the_railway_rule_and_stays_feasible():
    rng = np.random.default_rng(0)
    for _ in range(30):
        inst = random_instance(rng)
        baseline = solve_deterministic(inst)[0]
        scenarios = generate(inst, 20, "test", "high", seed=3)
        for s, d in zip(simulate(baseline, scenarios), scenarios):
            # Feasible under the real durations, so the resource flow covers all conflicts.
            assert violations(inst, s, d) == []
            for j in range(inst.n):
                ends = [s[i] + d[i] for i in baseline.predecessors[j]]
                assert s[j] == max([baseline.starts[j], *ends])


def test_baseline_is_executed_as_planned_when_nothing_overruns():
    baseline = solve_deterministic(TOY)[0]
    scenarios = np.array([TOY.durations, (0, 1, 1, 1, 0)], dtype=float)
    assert (simulate(baseline, scenarios) == baseline.starts).all()


def test_metrics_by_hand():
    # Jobs 2 then 3 in sequence (finish 4), job 1 alongside.
    baseline = build_baseline(TOY, (0, 0, 0, 2, 4), TOY.durations)
    scenarios = np.array([(0, 3, 2, 2, 0), (0, 3, 4, 3, 0)], dtype=float)  # makespans 4 and 7
    m = evaluate(baseline, scenarios, deadline=5)
    assert m["on_time_probability"] == 0.5
    assert m["expected_tardiness"] == 1.0
    assert m["expected_makespan"] == 5.5
    # Work bounds are 3.5 and 5, so no schedule is ruled out at deadline 5.
    assert on_time_ceiling(TOY, scenarios, 5) == 1.0
    assert on_time_ceiling(TOY, scenarios, 4) == 0.5


def test_no_baseline_beats_the_ceiling():
    rng = np.random.default_rng(1)
    for _ in range(20):
        inst = random_instance(rng)
        baseline = solve_deterministic(inst)[0]
        scenarios = generate(inst, 200, "test", "medium", seed=1)
        deadline = 1.1 * baseline.planned_makespan
        assert evaluate(baseline, scenarios, deadline)["on_time_probability"] <= on_time_ceiling(inst, scenarios, deadline)


@pytest.mark.parametrize("level, std", [("low", np.sqrt([3, 2, 2]) / np.sqrt(3)),
                                        ("medium", np.array([3, 2, 2]) / np.sqrt(3)),
                                        ("high", np.array([3, 2, 2]))])
def test_scenarios_have_the_right_mean_and_spread(level, std):
    x = generate(TOY, 200_000, "train", level, seed=1)
    assert x.min() >= 0 and (x[:, [0, -1]] == 0).all()
    assert x.mean(axis=0) == pytest.approx(TOY.durations, abs=0.03)
    assert x[:, 1:4].std(axis=0) == pytest.approx(std, rel=0.02)


def test_scenarios_are_reproducible_and_splits_differ():
    train = generate(TOY, 50, "train", "high", seed=1)
    assert (train == generate(TOY, 50, "train", "high", seed=1)).all()
    assert (train != generate(TOY, 50, "test", "high", seed=1))[:, 1:4].all()


def test_list_operators_keep_precedence():
    rng = np.random.default_rng(2)
    for _ in range(50):
        inst = random_instance(rng)
        child = mutate(inst, crossover(random_list(inst, rng), random_list(inst, rng), rng), 0.5, rng)
        child = move_one(inst, child, rng)
        assert sorted(child) == list(range(inst.n))
        position = {j: i for i, j in enumerate(child)}
        assert all(position[i] < position[j] for i in range(inst.n) for j in inst.successors[i])


def test_worst_case_equals_trying_every_set_of_deviating_activities():
    rng = np.random.default_rng(3)
    for _ in range(10):
        inst = random_instance(rng, n=9)
        baseline = solve_deterministic(inst)[0]
        dev = max_deviations(inst, "medium", 0.9)
        for gamma in (0, 1, 3):
            sets = [s for g in range(gamma + 1) for s in combinations(range(inst.n), g)]
            scenarios = np.array([[d + dev[j] * (j in s) for j, d in enumerate(inst.durations)] for s in sets])
            brute_force = (simulate(baseline, scenarios) + scenarios).max()
            assert worst_case_makespan(baseline, dev, gamma) == pytest.approx(brute_force)


def test_deviation_for_exponential_is_the_quantile():
    x = generate(TOY, 200_000, "train", "high", seed=1)
    limit = TOY.durations + max_deviations(TOY, "high", 0.9)
    assert (x <= limit)[:, 1:4].mean(axis=0) == pytest.approx(0.9, abs=0.01)


def test_searches_find_the_best_list_on_small_instances():
    rng = np.random.default_rng(4)
    for _ in range(5):
        inst = random_instance(rng, n=8)
        initial = solve_deterministic(inst)[0]
        lists = [(0, *p, 7) for p in permutations(range(1, 7))]
        rank = lambda p: {j: i for i, j in enumerate(p)}
        lists = [p for p in lists if all(rank(p)[i] < rank(p)[j] for i in range(8) for j in inst.successors[i])]
        baselines = [build_baseline(inst, s, inst.durations)
                     for s in {serial_sgs(inst, p, inst.durations) for p in lists}]
        training = generate(inst, 50, "train", "high", seed=1)
        deadline = 1.1 * initial.planned_makespan
        info = solve_stochastic(inst, initial, training, deadline, 1500, seed=1)[1]
        assert info.score == min(saa_score(b, training, deadline) for b in baselines)
        dev = max_deviations(inst, "medium", 0.9)
        info = solve_robust(inst, initial, dev, 2, 1500, seed=1)[1]
        assert info.score[0] == min(worst_case_makespan(b, dev, 2) for b in baselines)


def test_search_is_reproducible_feasible_and_never_worse_than_its_start():
    inst = random_instance(np.random.default_rng(5), n=20)
    initial = solve_deterministic(inst)[0]
    training = generate(inst, 50, "train", "medium", seed=1)
    runs = [solve_stochastic(inst, initial, training, 1.1 * initial.planned_makespan, 300, seed=7) for _ in range(2)]
    assert runs[0][0] == runs[1][0]
    baseline, info = runs[0]
    assert info.n_schedules == 300
    assert info.score <= saa_score(initial, training, 1.1 * initial.planned_makespan)
    assert violations(inst, baseline.starts, inst.durations) == []


@needs_data
def test_parser_reads_j301_1():
    inst = parse_sm(DATA / "j30" / "j301_1.sm")
    assert inst.n == 32 and inst.capacities == (12, 13, 4, 12)
    assert inst.successors[0] == (1, 2, 3) and inst.successors[31] == ()
    assert inst.durations[1] == 8 and inst.demands[1] == (4, 0, 0, 0)


@needs_data
def test_known_optima_on_a_sample():
    instances, optima = load_set(DATA / "j30"), parse_optima(DATA / "j30opt.sm")
    assert len(instances) == 480 and {i.name for i in instances} == set(optima)
    for inst in instances[::60]:
        assert solve_deterministic(inst)[0].planned_makespan == optima[inst.name]
