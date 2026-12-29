"""Incremental statistical calculator for adaptive baseline updates.

Mathematical Formulation:
Uses parallel sum-of-squares (Chan et al. / Welford formulation) to compute exact
population standard deviation without storing or replaying historical observation samples.
"""

import math

from engine.learning.models import BaselineStatistics


class IncrementalBaselineCalculator:
    """Computes exact population aggregate statistics incrementally."""

    def update(
        self,
        existing_statistics: BaselineStatistics,
        new_values: list[float],
    ) -> BaselineStatistics:
        """Combine existing baseline statistics with a list of new eligible observation values.

        Args:
            existing_statistics: BaselineStatistics representing previously learned distribution.
            new_values: List of newly observed measurement values to incorporate.

        Returns:
            Updated BaselineStatistics representing the combined distribution.

        Raises:
            ValueError: If any new value is non-finite (NaN, +Inf, -Inf).
        """
        # Validate all new values are finite
        for val in new_values:
            if not math.isfinite(val):
                raise ValueError(f"Cannot incorporate non-finite value into baseline: {val}")

        # Edge case: No new values to incorporate
        if not new_values:
            return existing_statistics

        n2 = len(new_values)
        min2 = min(new_values)
        max2 = max(new_values)
        mean2 = sum(new_values) / float(n2)
        sum_sq_diff2 = sum((x - mean2) ** 2 for x in new_values)

        # Edge case: Baseline has 0 prior samples
        if existing_statistics.sample_count == 0:
            var = sum_sq_diff2 / float(n2)
            std = math.sqrt(max(0.0, var))
            return BaselineStatistics(
                sample_count=n2,
                mean=mean2,
                standard_deviation=std,
                minimum=min2,
                maximum=max2,
            )

        n1 = existing_statistics.sample_count
        mean1 = existing_statistics.mean
        std1 = existing_statistics.standard_deviation
        min1 = existing_statistics.minimum
        max1 = existing_statistics.maximum

        # Sum of squared deviations from mean for existing baseline
        sum_sq_diff1 = n1 * (std1 ** 2)

        # Combined sample count
        n = n1 + n2

        # Combined mean
        mean = (n1 * mean1 + n2 * mean2) / float(n)

        # Combined sum of squared deviations via parallel formulation
        delta = mean2 - mean1
        sum_sq_diff = sum_sq_diff1 + sum_sq_diff2 + (float(n1 * n2) / float(n)) * (delta ** 2)

        # Combined population standard deviation
        var = sum_sq_diff / float(n)
        std = math.sqrt(max(0.0, var))

        # Combined minimum and maximum
        minimum = min(min1, min2)
        maximum = max(max1, max2)

        return BaselineStatistics(
            sample_count=n,
            mean=mean,
            standard_deviation=std,
            minimum=minimum,
            maximum=maximum,
        )
