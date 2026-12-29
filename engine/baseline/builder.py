"""Pure analytical historical baseline profile builder."""

from collections import defaultdict
from datetime import datetime
import math
from backend.app.models.observation import Observation, ParameterType
from engine.baseline.models import BaselineProfile, InsufficientDataError
from engine.quality.evaluator import QualityEvaluator


class BaselineBuilder:
    """Pure analytical engine that constructs baseline profiles from valid observations.

    Architectural Rules:
    - Operates purely in-memory on supplied Observation collections.
    - Zero imports of SQLAlchemy, database sessions, PostgreSQL drivers, or FastAPI.
    - Automatically filters for QualityStatus.VALID observations via QualityEvaluator.
    - Uses Population Standard Deviation consistently for historical baseline profiles.
    - Never fabricates placeholder statistics when valid data is absent.
    """

    @staticmethod
    def calculate_statistics(values: list[float]) -> tuple[float, float, float, float]:
        """Compute population descriptive statistics for a sequence of values.

        Args:
            values: Non-empty list of finite numerical values.

        Returns:
            Tuple of (mean, population_std_dev, min_val, max_val).

        Raises:
            InsufficientDataError: If values sequence is empty.
        """
        n = len(values)
        if n == 0:
            raise InsufficientDataError("Cannot compute statistics on an empty value list.")

        mean = sum(values) / n
        # Population variance: sum((x - mu)^2) / N
        variance = sum((x - mean) ** 2 for x in values) / n
        std_dev = math.sqrt(variance)
        min_val = min(values)
        max_val = max(values)

        return (
            round(mean, 4),
            round(std_dev, 4),
            round(min_val, 4),
            round(max_val, 4),
        )

    @classmethod
    def build_parameter_profile(
        cls,
        observations: list[Observation],
        parameter: ParameterType | str,
        site_id: str | None = None,
    ) -> BaselineProfile:
        """Construct a baseline profile for a single hazard parameter.

        Args:
            observations: Input collection of Canonical Observations.
            parameter: Target ParameterType or string.
            site_id: Optional site filter. If None, derived from the first valid observation.

        Returns:
            BaselineProfile instance.

        Raises:
            InsufficientDataError: If zero valid observations match parameter and site.
        """
        target_param = parameter if isinstance(parameter, ParameterType) else ParameterType(parameter)

        # Quality filter: only retain QualityStatus.VALID observations
        valid_obs = QualityEvaluator.filter_valid(observations)

        # Filter by parameter and site
        matching = [o for o in valid_obs if o.parameter == target_param]
        if site_id is not None:
            matching = [o for o in matching if o.site_id == site_id]

        if not matching:
            target_site_str = site_id or "unspecified"
            raise InsufficientDataError(
                f"Insufficient valid data to build baseline for parameter '{target_param.value}' "
                f"at site '{target_site_str}' (valid sample count: 0)."
            )

        resolved_site_id = site_id or matching[0].site_id
        values = [o.value for o in matching]
        mean, std_dev, min_val, max_val = cls.calculate_statistics(values)

        start_time = min(o.timestamp for o in matching)
        end_time = max(o.timestamp for o in matching)

        return BaselineProfile(
            site_id=resolved_site_id,
            parameter=target_param,
            sample_count=len(matching),
            mean=mean,
            standard_deviation=std_dev,
            minimum=min_val,
            maximum=max_val,
            start_time=start_time,
            end_time=end_time,
        )

    @classmethod
    def build(
        cls,
        observations: list[Observation],
        site_id: str | None = None,
    ) -> list[BaselineProfile]:
        """Construct parameter-specific baseline profiles from a collection of observations.

        Args:
            observations: Collection of Canonical Observations.
            site_id: Optional site identifier filter.

        Returns:
            List of BaselineProfile instances for all parameters present with valid data.

        Raises:
            InsufficientDataError: If the collection contains zero valid observations.
        """
        valid_obs = QualityEvaluator.filter_valid(observations)
        if site_id is not None:
            valid_obs = [o for o in valid_obs if o.site_id == site_id]

        if not valid_obs:
            target_site_str = site_id or "any site"
            raise InsufficientDataError(
                f"Cannot build baseline profiles: zero valid observations found for {target_site_str}."
            )

        # Group by site_id and parameter
        grouped: dict[tuple[str, ParameterType], list[Observation]] = defaultdict(list)
        for obs in valid_obs:
            grouped[(obs.site_id, obs.parameter)].append(obs)

        profiles: list[BaselineProfile] = []
        for (group_site, param), group_observations in grouped.items():
            values = [o.value for o in group_observations]
            mean, std_dev, min_val, max_val = cls.calculate_statistics(values)
            start_time = min(o.timestamp for o in group_observations)
            end_time = max(o.timestamp for o in group_observations)

            profiles.append(
                BaselineProfile(
                    site_id=group_site,
                    parameter=param,
                    sample_count=len(group_observations),
                    mean=mean,
                    standard_deviation=std_dev,
                    minimum=min_val,
                    maximum=max_val,
                    start_time=start_time,
                    end_time=end_time,
                )
            )

        # Sort deterministically by parameter name
        profiles.sort(key=lambda p: (p.site_id, p.parameter.value))
        return profiles
