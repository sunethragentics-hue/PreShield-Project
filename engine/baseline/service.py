"""Service layer orchestrating observation retrieval, baseline building, and profile persistence."""

from datetime import datetime, timezone
from sqlalchemy.orm import Session
from backend.app.models.observation import Observation, ParameterType
from backend.app.models.observation_db import ObservationDB
from backend.app.services.baseline_repository import BaselineRepository
from backend.app.services.observation_repository import ObservationRepository
from engine.baseline.builder import BaselineBuilder
from engine.baseline.models import BaselineProfile, InsufficientDataError


class BaselineService:
    """Application service for generating and storing historical baseline profiles.

    Architectural Boundary:
    Coordinates database retrieval and persistence, while delegating all analytical
    and statistical computations strictly to BaselineBuilder.
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.obs_repo = ObservationRepository(db)
        self.baseline_repo = BaselineRepository(db)

    @staticmethod
    def _to_canonical(db_record: ObservationDB) -> Observation:
        """Convert an ObservationDB database record to a Canonical Observation."""
        ts = (
            db_record.timestamp
            if db_record.timestamp.tzinfo is not None
            else db_record.timestamp.replace(tzinfo=timezone.utc)
        )
        rcv = (
            db_record.received_at
            if db_record.received_at.tzinfo is not None
            else db_record.received_at.replace(tzinfo=timezone.utc)
        )
        return Observation(
            observation_id=db_record.observation_id,
            timestamp=ts,
            received_at=rcv,
            site_id=db_record.site_id,
            source_id=db_record.source_id,
            sensor_id=db_record.sensor_id,
            parameter=ParameterType(db_record.parameter),
            value=db_record.value,
            unit=db_record.unit,
            quality_score=db_record.quality_score,
            reliability_score=db_record.reliability_score,
            latitude=db_record.latitude,
            longitude=db_record.longitude,
            metadata=db_record.metadata_json or {},
        )

    def compute_and_persist_baseline(
        self,
        site_id: str,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 10000,
        persist: bool = True,
    ) -> list[BaselineProfile]:
        """Query historical observations, construct baseline profiles via BaselineBuilder, and persist.

        Args:
            site_id: Monitoring site identifier.
            start_time: Optional start timestamp filter.
            end_time: Optional end timestamp filter.
            limit: Maximum database records to retrieve.
            persist: Whether to commit computed profiles to the database.

        Returns:
            List of generated BaselineProfile objects.

        Raises:
            InsufficientDataError: If no valid observations exist to construct a baseline.
        """
        records = self.obs_repo.get_by_time_range(
            site_id=site_id,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
        )

        if not records:
            raise InsufficientDataError(
                f"No observation records found for site '{site_id}' within the specified time window."
            )

        canonical_observations = [self._to_canonical(r) for r in records]

        # Analytical computation executed entirely in BaselineBuilder
        profiles = BaselineBuilder.build(canonical_observations, site_id=site_id)

        if persist and profiles:
            self.baseline_repo.create_batch(profiles)

        return profiles
