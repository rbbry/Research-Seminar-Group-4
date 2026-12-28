import numpy as np
import pytest

from rcpsp.instance import parse_instance
from rcpsp.scenarios import LEVELS, generate_scenarios

N = 200_000


@pytest.mark.parametrize("level", LEVELS)
def test_mean_is_the_nominal_duration(example, level):
    x = generate_scenarios(example, N, "training", level, seed=1)
    assert x.mean(axis=0) == pytest.approx(np.array(example.durations), abs=0.06)


def test_spread_and_limits_of_each_level(example):
    d = np.array(example.durations[1:-1], dtype=float)
    low, medium, high = (generate_scenarios(example, N, "training", v, seed=1)[:, 1:-1] for v in LEVELS)
    # Standard deviation of U(a, b) is (b - a) / sqrt(12), of Exp(d) it is d.
    assert low.std(axis=0) == pytest.approx(2 * np.sqrt(d) / np.sqrt(12), rel=0.02)
    assert medium.std(axis=0) == pytest.approx(2 * d / np.sqrt(12), rel=0.02)
    assert high.std(axis=0) == pytest.approx(d, rel=0.02)
    assert (low >= d - np.sqrt(d)).all() and (low <= d + np.sqrt(d)).all()
    assert (medium >= 0).all() and (medium <= 2 * d).all()
    assert (high >= 0).all()
    # Half of the values of Exp(d) lie below d * ln(2); this would not hold for other shapes.
    assert (high < d * np.log(2)).mean(axis=0) == pytest.approx(0.5, abs=0.01)


def test_real_instance_has_no_negative_durations_and_empty_dummies(data_dir):
    inst = parse_instance(data_dir / "j30" / "j301_1.sm")
    for level in LEVELS:
        x = generate_scenarios(inst, 1000, "test", level, seed=1)
        assert x.shape == (1000, 32)
        assert (x >= 0).all()
        assert (x[:, [0, -1]] == 0).all()


def test_same_seed_repeats_and_everything_else_differs(example, data_dir):
    def draw(inst=example, stream="training", seed=1):
        return generate_scenarios(inst, 100, stream, "medium", seed)[:, 1:7]

    assert (draw() == draw()).all()
    assert not np.isin(draw(stream="test"), draw()).any()  # not a single value in common
    assert not np.isin(draw(stream="validation"), draw()).any()
    assert not np.isin(draw(stream="validation"), draw(stream="test")).any()
    assert not np.isin(draw(seed=2), draw()).any()
    first, second = (parse_instance(data_dir / "j30" / f"j301_{i}.sm") for i in (1, 2))
    ratio = [draw(inst) / inst.durations[1:7] for inst in (first, second)]
    assert not np.isclose(ratio[0], ratio[1]).all()


def test_a_shorter_run_is_the_beginning_of_a_longer_one(example):
    short = generate_scenarios(example, 100, "training", "high", seed=1)
    long = generate_scenarios(example, 500, "training", "high", seed=1)
    assert (short == long[:100]).all()


def test_unknown_names_are_rejected(example):
    with pytest.raises(ValueError, match="unknown variability level"):
        generate_scenarios(example, 1, "test", "extreme", seed=1)
    with pytest.raises(KeyError):
        generate_scenarios(example, 1, "exam", "low", seed=1)
