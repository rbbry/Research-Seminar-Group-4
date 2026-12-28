import pandas as pd
import pytest

from rcpsp.analysis import holm, paired_test, summary_table, wilcoxon_table


def test_holm_by_hand():
    # Sorted: 0.01 x 3 = 0.03, 0.03 x 2 = 0.06, 0.04 x 1 = 0.04, raised to 0.06.
    assert holm([0.04, 0.01, 0.03]) == pytest.approx([0.06, 0.03, 0.06])
    assert holm([0.5, 0.9]) == pytest.approx([1.0, 1.0])


def test_paired_test():
    zero = pd.Series([0.0] * 6)
    # Six differences with the same sign: the exact two-sided p-value is 2 / 2^6.
    result = paired_test(pd.Series([1.0, 2, 3, 4, 5, 6]), zero)
    assert result["p"] == pytest.approx(2 / 64)
    assert result["Mean difference"] == 3.5 and result["Instances that differ"] == 6
    # Instances without a difference are not used by the test.
    assert paired_test(pd.Series([1.0, 2, 3, 0, 0, 0]), zero)["p"] == pytest.approx(2 / 8)
    assert paired_test(zero, zero)["p"] == 1.0


def test_tables_on_made_up_numbers():
    """Two instances with invented values, only to check the arithmetic."""
    rows = []
    for label, probabilities in {"Deterministic": (0.2, 0.4), "Stochastic (SAA)": (0.3, 0.6),
                                 "Adjustable robust (Γ = 10)": (0.2, 0.5),
                                 "Adjustable robust (Γ = 2)": (0.2, 0.4)}.items():
        for name, p in zip(("a", "b"), probabilities):
            rows.append({"instance": name, "level": "low", "label": label, "on_time_probability": p,
                         "expected_tardiness": 1, "planned_makespan": 10, "expected_makespan": 11,
                         "percentile_90_makespan": 12, "mean_start_time_deviation": 1,
                         "computation_time_s": 1, "same_as_deterministic": p in (0.2, 0.4)})
    runs = pd.DataFrame(rows)
    table = summary_table(runs, "low")
    assert table.loc["Stochastic (SAA)", "On-time probability"] == pytest.approx(0.45)
    assert table.loc["Adjustable robust (Γ = 10)", "Same schedule as deterministic"] == 1
    tests = wilcoxon_table(runs)
    assert len(tests) == 6 * 5  # six metrics, five comparisons
    assert list(tests["First"][:3]) == [
        "Stochastic (SAA)", "Adjustable robust (Γ = 2)", "Adjustable robust (Γ = 10)"]
    assert tests["Mean difference"][0] == pytest.approx(0.15)
