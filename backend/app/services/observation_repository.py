"""Repository layer for canonical observation persistence."""

from datetime import datetime
from uuid import UUID
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from backend.app.models.observation import Observation
from backend.app.models.observation_db import ObservationDB


class ObservationRepository:
    """Data-access repository for managing ObservationDB entities."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, observation: Observation) -> ObservationDB:
        """Persist a single canonical observation record.

        Args:
            observation: Validated canonical Observation Pydantic contract.

        Returns:
            The created ObservationDB entity.
        """
        record = ObservationDB(
            observation_id=observation.observation_id,
            timestamp=observation.timestamp,
            received_at=observation.received_at,
            site_id=observation.site_id,
            source_id=observation.source_id,
            sensor_id=observation.sensor_id,
            parameter=observation.parameter.value,
            value=observation.value,
            unit=observation.unit,
            quality_score=observation.quality_score,
            reliability_score=observation.reliability_score,
            latitude=observation.latitude,
            longitude=observation.longitude,
            metadata_json=observation.metadata,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def create_batch(self, observations: list[Observation]) -> list[ObservationDB]:
        """Persist a batch of canonical observations efficiently.

        Args:
            observations: List of validated canonical Observation models.

        Returns:
            List of created ObservationDB entities.
        """
        records = [
            ObservationDB(
                observation_id=obs.observation_id,
                timestamp=obs.timestamp,
                received_at=obs.received_at,
                site_id=obs.site_id,
                source_id=obs.source_id,
                sensor_id=obs.sensor_id,
                parameter=obs.parameter.value,
                value=obs.value,
                unit=obs.unit,
                quality_score=obs.quality_score,
                reliability_score=obs.reliability_score,
                latitude=obs.latitude,
                longitude=obs.longitude,
                metadata_json=obs.metadata,
            )
            for obs in observations
        ]
        self.db.add_all(records)
        self.db.flush()
        return records

    def get_by_id(self, observation_id: UUID | str) -> ObservationDB | None:
        """Retrieve an observation by its unique UUID identifier."""
        target_uuid = UUID(str(observation_id)) if isinstance(observation_id, str) else observation_id
        stmt = select(ObservationDB).where(ObservationDB.observation_id == target_uuid)
        return self.db.scalars(stmt).first()

    def get_by_site_id(self, site_id: str, limit: int = 100, offset: int = 0) -> list[ObservationDB]:
        """Retrieve observations for a specific monitoring site, ordered newest first."""
        stmt = (
            select(ObservationDB)
            .where(ObservationDB.site_id == site_id)
            .order_by(ObservationDB.timestamp.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def get_by_time_range(
        self,
        site_id: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        parameter: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ObservationDB]:
        """Retrieve observations within a temporal window with optional filters."""
        stmt = select(ObservationDB)
        if site_id:
            stmt = stmt.where(ObservationDB.site_id == site_id)
        if start_time:
            stmt = stmt.where(ObservationDB.timestamp >= start_time)
        if end_time:
            stmt = stmt.where(ObservationDB.timestamp <= end_time)
        if parameter:
            stmt = stmt.where(ObservationDB.parameter == parameter)

        stmt = stmt.order_by(ObservationDB.timestamp.asc()).offset(offset).limit(limit)
        return list(self.db.scalars(stmt).all())

    def count(self, site_id: str | None = None, parameter: str | None = None) -> int:
        """Count total observations matching criteria."""
        stmt = select(func.count(ObservationDB.observation_id))
        if site_id:
            stmt = stmt.where(ObservationDB.site_id == site_id)
        if parameter:
            stmt = stmt.where(ObservationDB.parameter == parameter)
        return self.db.scalar(stmt) or 0
