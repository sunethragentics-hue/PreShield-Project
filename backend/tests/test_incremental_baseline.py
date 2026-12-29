"""Unit tests for Phase 7 IncrementalBaselineCalculator."""

import math
import pytest

from engine.learning.incremental import IncrementalBaselineCalculator
from engine.learning.models import BaselineStatistics


def _ground_truth_stats(values: list[float]) -> BaselineStatistics:
    n = len(values)
    mean = sum(values) / float(n)
    var = sum((x - mean) ** 2 for x in values) / float(n)
    std = math.sqrt(max(0.0, var))
    return BaselineStatistics(
        sample_count=n,
        mean=mean,
        standard_deviation=std,
        minimum=min(values),
        maximum=max(values),
    )


def test_13_empty_update() -> None:
    """Test 13: Verify updating with empty list returns original statistics unchanged."""
    calc = IncrementalBaselineCalculator()
    orig = BaselineStatistics(
        sample_count=10,
        mean=20.0,
        standard_deviation=2.5,
        minimum=15.0,
        maximum=25.0,
    )
    result = calc.update(orig, [])
    assert result == orig


def test_14_first_batch_calculation() -> None:
    """Test 14: Verify initial calculation with zero prior samples."""
    calc = IncrementalBaselineCalculator()
    empty = BaselineStatistics(sample_count=0, mean=0.0, standard_deviation=0.0, minimum=0.0, maximum=0.0)
    values = [10.0, 12.0, 14.0, 16.0]
    result = calc.update(empty, values)

    expected = _ground_truth_stats(values)
    assert result.sample_count == 4
    assert result.mean == 13.0
    assert math.isclose(result.standard_deviation, math.sqrt(5.0))
    assert result.minimum == 10.0
    assert result.maximum == 16.0
    assert result == expected


def test_15_incremental_mean() -> None:
    """Test 15: Verify incremental mean calculation."""
    calc = IncrementalBaselineCalculator()
    batch1 = [10.0, 12.0, 14.0, 16.0]
    batch2 = [18.0, 20.0]
    stats1 = _ground_truth_stats(batch1)
    stats2 = calc.update(stats1, batch2)

    assert stats2.sample_count == 6
    assert stats2.mean == 15.0


def test_16_incremental_population_standard_deviation() -> None:
    """Test 16: Verify exact population standard deviation matches sqrt(35/3)."""
    calc = IncrementalBaselineCalculator()
    batch1 = [10.0, 12.0, 14.0, 16.0]
    batch2 = [18.0, 20.0]
    stats1 = _ground_truth_stats(batch1)
    stats2 = calc.update(stats1, batch2)

    expected_std = math.sqrt(35.0 / 3.0)
    assert math.isclose(stats2.standard_deviation, expected_std, rel_tol=1e-9)


def test_17_incremental_minimum() -> None:
    """Test 17: Verify minimum updates correctly when a lower value is introduced."""
    calc = IncrementalBaselineCalculator()
    stats = BaselineStatistics(sample_count=4, mean=10.0, standard_deviation=1.0, minimum=8.0, maximum=12.0)
    updated = calc.update(stats, [5.0, 9.0])
    assert updated.minimum == 5.0
    assert updated.maximum == 12.0


def test_18_incremental_maximum() -> None:
    """Test 18: Verify maximum updates correctly when a higher value is introduced."""
    calc = IncrementalBaselineCalculator()
    stats = BaselineStatistics(sample_count=4, mean=10.0, standard_deviation=1.0, minimum=8.0, maximum=12.0)
    updated = calc.update(stats, [9.0, 15.0])
    assert updated.maximum == 15.0
    assert updated.minimum == 8.0


def test_19_combined_statistics_match_ground_truth() -> None:
    """Test 19: Verify combined statistics exactly match batch ground truth."""
    calc = IncrementalBaselineCalculator()
    batch1 = [5.5, 7.2, 9.8, 12.4, 15.1]
    batch2 = [14.0, 16.5, 18.2, 21.0]

    stats1 = _ground_truth_stats(batch1)
    result = calc.update(stats1, batch2)
    ground_truth = _ground_truth_stats(batch1 + batch2)

    assert result.sample_count == ground_truth.sample_count
    assert math.isclose(result.mean, ground_truth.mean, rel_tol=1e-9)
    assert math.isclose(result.standard_deviation, ground_truth.standard_deviation, rel_tol=1e-9)
    assert result.minimum == ground_truth.minimum
    assert result.maximum == ground_truth.maximum


def test_20_multiple_updates() -> None:
    """Test 20: Verify consecutive updates maintain exact mathematical accuracy."""
    calc = IncrementalBaselineCalculator()
    batches = [
        [10.0, 11.0, 12.0],
        [13.0, 14.0],
        [15.0, 16.0, 17.0, 18.0],
    ]
    curr = _ground_truth_stats(batches[0])
    for b in batches[1:]:
        curr = calc.update(curr, b)

    all_values = [x for b in batches for x in b]
    expected = _ground_truth_stats(all_values)

    assert curr.sample_count == expected.sample_count
    assert math.isclose(curr.mean, expected.mean, rel_tol=1e-9)
    assert math.isclose(curr.standard_deviation, expected.standard_deviation, rel_tol=1e-9)


def test_21_zero_existing_baseline() -> None:
    """Test 21: Verify updating an empty baseline yields the new values' exact distribution."""
    calc = IncrementalBaselineCalculator()
    empty = BaselineStatistics(sample_count=0, mean=0.0, standard_deviation=0.0, minimum=0.0, maximum=0.0)
    values = [42.0]
    result = calc.update(empty, values)
    assert result.sample_count == 1
    assert result.mean == 42.0
    assert result.standard_deviation == 0.0
    assert result.minimum == 42.0
    assert result.maximum == 42.0


def test_22_non_finite_value_rejection() -> None:
    """Test 22: Verify NaN, +Inf, -Inf raise ValueError."""
    calc = IncrementalBaselineCalculator()
    stats = BaselineStatistics(sample_count=2, mean=10.0, standard_deviation=1.0, minimum=9.0, maximum=11.0)

    with pytest.raises(ValueError, match="non-finite"):
        calc.update(stats, [float("nan")])

    with pytest.raises(ValueError, match="non-finite"):
        calc.update(stats, [float("inf")])

    with pytest.raises(ValueError, match="non-finite"):
        calc.update(stats, [float("-inf")])


def test_23_deterministic_output() -> None:
    """Test 23: Verify identical inputs produce bit-identical BaselineStatistics."""
    calc = IncrementalBaselineCalculator()
    stats = BaselineStatistics(sample_count=4, mean=13.0, standard_deviation=math.sqrt(5.0), minimum=10.0, maximum=16.0)
    res1 = calc.update(stats, [18.0, 20.0])
    res2 = calc.update(stats, [18.0, 20.0])
    assert res1 == res2
