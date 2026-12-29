"""Repository layer for persisting and retrieving baseline versions."""

from typing import Sequence
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.baseline_version_db import BaselineVersionDB
from engine.learning.models import BaselineVersion


class BaselineVersionRepository:
    """Database repository for baseline version records."""

    def __init__(self, db: Session) -> None:
        """Initialize repository with SQLAlchemy database session."""
        self.db = db

    def create(self, version: BaselineVersion) -> BaselineVersionDB:
        """Persist a single baseline version record."""
        param_str = (
            version.parameter.value
            if hasattr(version.parameter, "value")
            else str(version.parameter)
        )
        db_record = BaselineVersionDB(
            id=version.version_id,
            site_id=version.site_id,
            parameter=param_str,
            version_number=version.version_number,
            sample_count=version.statistics.sample_count,
            mean=version.statistics.mean,
            standard_deviation=version.statistics.standard_deviation,
            minimum=version.statistics.minimum,
            maximum=version.statistics.maximum,
            source_observation_ids=[str(uid) for uid in version.source_observation_ids],
            parent_version_id=version.parent_version_id,
            created_at=version.created_at,
        )
        self.db.add(db_record)
        self.db.commit()
        self.db.refresh(db_record)
        return db_record

    def get_by_id(self, version_id: UUID) -> BaselineVersionDB | None:
        """Retrieve a baseline version by primary key UUID."""
        stmt = select(BaselineVersionDB).where(BaselineVersionDB.id == version_id)
        return self.db.scalars(stmt).first()

    def get_latest(self, site_id: str, parameter: str) -> BaselineVersionDB | None:
        """Retrieve the latest baseline version for a given site and parameter."""
        stmt = (
            select(BaselineVersionDB)
            .where(
                BaselineVersionDB.site_id == site_id,
                BaselineVersionDB.parameter == parameter,
            )
            .order_by(BaselineVersionDB.version_number.desc())
        )
        return self.db.scalars(stmt).first()

    def get_by_site(self, site_id: str, limit: int = 50) -> Sequence[BaselineVersionDB]:
        """Retrieve baseline versions for a monitoring site ordered by created_at descending."""
        stmt = (
            select(BaselineVersionDB)
            .where(BaselineVersionDB.site_id == site_id)
            .order_by(BaselineVersionDB.created_at.desc())
            .limit(limit)
        )
        return self.db.scalars(stmt).all()

    def get_lineage(self, version_id: UUID) -> list[BaselineVersionDB]:
        """Traverse the version hierarchy from root (oldest) to the target version (newest)."""
        chain: list[BaselineVersionDB] = []
        curr_id: UUID | None = version_id
        visited: set[UUID] = set()

        while curr_id is not None:
            if curr_id in visited:
                break
            visited.add(curr_id)

            record = self.get_by_id(curr_id)
            if record is None:
                break

            chain.append(record)
            curr_id = record.parent_version_id

        chain.reverse()
        return chain
