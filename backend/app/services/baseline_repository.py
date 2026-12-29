"""Repository layer for persisting and retrieving baseline profiles."""

from typing import Sequence
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.app.models.baseline_profile_db import BaselineProfileDB
from engine.baseline.models import BaselineProfile


class BaselineRepository:
    """Database repository for baseline profile records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, profile: BaselineProfile) -> BaselineProfileDB:
        """Persist a single baseline profile."""
        db_record = BaselineProfileDB(
            id=profile.profile_id,
            site_id=profile.site_id,
            parameter=profile.parameter.value if hasattr(profile.parameter, "value") else str(profile.parameter),
            sample_count=profile.sample_count,
            mean=profile.mean,
            standard_deviation=profile.standard_deviation,
            minimum=profile.minimum,
            maximum=profile.maximum,
            start_time=profile.start_time,
            end_time=profile.end_time,
            created_at=profile.created_at,
        )
        self.db.add(db_record)
        self.db.commit()
        self.db.refresh(db_record)
        return db_record

    def create_batch(self, profiles: list[BaselineProfile]) -> list[BaselineProfileDB]:
        """Persist a list of baseline profiles atomically."""
        records: list[BaselineProfileDB] = []
        for profile in profiles:
            db_record = BaselineProfileDB(
                id=profile.profile_id,
                site_id=profile.site_id,
                parameter=profile.parameter.value if hasattr(profile.parameter, "value") else str(profile.parameter),
                sample_count=profile.sample_count,
                mean=profile.mean,
                standard_deviation=profile.standard_deviation,
                minimum=profile.minimum,
                maximum=profile.maximum,
                start_time=profile.start_time,
                end_time=profile.end_time,
                created_at=profile.created_at,
            )
            self.db.add(db_record)
            records.append(db_record)

        self.db.commit()
        for r in records:
            self.db.refresh(r)
        return records

    def get_by_id(self, profile_id: UUID) -> BaselineProfileDB | None:
        """Retrieve a baseline profile by primary key UUID."""
        stmt = select(BaselineProfileDB).where(BaselineProfileDB.id == profile_id)
        return self.db.scalars(stmt).first()

    def get_by_site(self, site_id: str, limit: int = 50) -> Sequence[BaselineProfileDB]:
        """Retrieve baseline profiles for a monitoring site ordered by creation date descending."""
        stmt = (
            select(BaselineProfileDB)
            .where(BaselineProfileDB.site_id == site_id)
            .order_by(BaselineProfileDB.created_at.desc())
            .limit(limit)
        )
        return self.db.scalars(stmt).all()

    def get_by_site_and_parameter(
        self, site_id: str, parameter: str, limit: int = 50
    ) -> Sequence[BaselineProfileDB]:
        """Retrieve baseline profiles for a site and parameter."""
        stmt = (
            select(BaselineProfileDB)
            .where(
                BaselineProfileDB.site_id == site_id,
                BaselineProfileDB.parameter == parameter,
            )
            .order_by(BaselineProfileDB.created_at.desc())
            .limit(limit)
        )
        return self.db.scalars(stmt).all()
