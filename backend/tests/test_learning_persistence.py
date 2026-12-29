"""Integration tests for Phase 7 Baseline Version Database Persistence (Tests 57-62).

Rules tested:
- 57. BaselineVersion persistence and retrieval by ID
- 58. Retrieval of latest baseline version by site and parameter
- 59. Retrieval of all baseline versions by site
- 60. Lineage chain traversal from root to leaf
- 61. Preservation of parent_version_id foreign reference
- 62. Verification that baseline_profiles table is unaffected and functioning
"""

import math
from datetime import datetime, timezone
from uuid import UUID, uuid4
import pytest
from sqlalchemy.orm import Session

from backend.app.models.baseline_profile_db import BaselineProfileDB
from backend.app.models.observation import ParameterType
from backend.app.services.baseline_version_repository import BaselineVersionRepository
from engine.learning.models import BaselineStatistics, BaselineVersion


def _make_version(
    site_id: str = "SITE-PERSIST-01",
    parameter: ParameterType = ParameterType.WATER_LEVEL,
    version_number: int = 1,
    sample_count: int = 4,
    mean: float = 13.0,
    parent_version_id: UUID | None = None,
) -> BaselineVersion:
    return BaselineVersion(
        version_id=uuid4(),
        site_id=site_id,
        parameter=parameter,
        version_number=version_number,
        statistics=BaselineStatistics(
            sample_count=sample_count,
            mean=mean,
            standard_deviation=math.sqrt(5.0),
            minimum=10.0,
            maximum=16.0,
        ),
        source_observation_ids=[uuid4(), uuid4()],
        parent_version_id=parent_version_id,
        created_at=datetime.now(timezone.utc),
    )


def test_57_version_persistence(db_session: Session):
    """Save BaselineVersion to DB and verify exact field retrieval."""
    repo = BaselineVersionRepository(db=db_session)
    v1 = _make_version()

    saved = repo.create(v1)
    assert saved.id == v1.version_id

    retrieved = repo.get_by_id(v1.version_id)
    assert retrieved is not None
    assert retrieved.id == v1.version_id
    assert retrieved.site_id == v1.site_id
    assert retrieved.parameter == v1.parameter.value
    assert retrieved.version_number == 1
    assert retrieved.sample_count == 4
    assert retrieved.mean == 13.0
    assert retrieved.parent_version_id is None
    assert len(retrieved.source_observation_ids) == 2


def test_58_latest_version_retrieval(db_session: Session):
    """get_latest() retrieves the highest version_number for a given site and parameter."""
    repo = BaselineVersionRepository(db=db_session)
    site = "SITE-PERSIST-02"

    v1 = _make_version(site_id=site, version_number=1, mean=10.0)
    repo.create(v1)

    v2 = _make_version(site_id=site, version_number=2, mean=12.0, parent_version_id=v1.version_id)
    repo.create(v2)

    v3 = _make_version(site_id=site, version_number=3, mean=14.0, parent_version_id=v2.version_id)
    repo.create(v3)

    latest = repo.get_latest(site_id=site, parameter="water_level")
    assert latest is not None
    assert latest.version_number == 3
    assert latest.mean == 14.0
    assert latest.id == v3.version_id


def test_59_site_retrieval(db_session: Session):
    """get_by_site() returns only matching site records ordered by created_at desc."""
    repo = BaselineVersionRepository(db=db_session)
    site_a = "SITE-FILTER-A"
    site_b = "SITE-FILTER-B"

    repo.create(_make_version(site_id=site_a, version_number=1))
    repo.create(_make_version(site_id=site_a, version_number=2))
    repo.create(_make_version(site_id=site_b, version_number=1))

    results_a = repo.get_by_site(site_a)
    assert len(results_a) == 2
    assert all(r.site_id == site_a for r in results_a)

    results_b = repo.get_by_site(site_b)
    assert len(results_b) == 1
    assert results_b[0].site_id == site_b


def test_60_lineage_retrieval(db_session: Session):
    """get_lineage() traverses parent links from root to leaf in chronological order."""
    repo = BaselineVersionRepository(db=db_session)
    site = "SITE-LINEAGE-01"

    v1 = _make_version(site_id=site, version_number=1)
    repo.create(v1)

    v2 = _make_version(site_id=site, version_number=2, parent_version_id=v1.version_id)
    repo.create(v2)

    v3 = _make_version(site_id=site, version_number=3, parent_version_id=v2.version_id)
    repo.create(v3)

    lineage = repo.get_lineage(v3.version_id)
    assert len(lineage) == 3
    assert [rec.id for rec in lineage] == [v1.version_id, v2.version_id, v3.version_id]
    assert [rec.version_number for rec in lineage] == [1, 2, 3]


def test_61_parent_relationship_persisted(db_session: Session):
    """Child version preserves valid parent_version_id reference in the database."""
    repo = BaselineVersionRepository(db=db_session)
    site = "SITE-PARENT-REF"

    v1 = _make_version(site_id=site, version_number=1)
    repo.create(v1)

    v2 = _make_version(site_id=site, version_number=2, parent_version_id=v1.version_id)
    repo.create(v2)

    rec = repo.get_by_id(v2.version_id)
    assert rec is not None
    assert rec.parent_version_id == v1.version_id


def test_62_no_regression_to_baseline_profiles(db_session: Session):
    """Existing baseline_profiles table operates independently without interference."""
    # Write a record to legacy baseline_profiles table
    now = datetime.now(timezone.utc)
    profile = BaselineProfileDB(
        site_id="SITE-LEGACY-01",
        parameter="water_level",
        sample_count=100,
        mean=15.0,
        standard_deviation=2.0,
        minimum=10.0,
        maximum=20.0,
        start_time=now,
        end_time=now,
        created_at=now,
    )
    db_session.add(profile)
    db_session.commit()
    db_session.refresh(profile)

    assert profile.id is not None
    assert profile.sample_count == 100

    # Write a new BaselineVersion record to baseline_versions table
    repo = BaselineVersionRepository(db=db_session)
    v1 = _make_version(site_id="SITE-LEGACY-01", version_number=1)
    repo.create(v1)

    # Verify both exist and are distinct
    retrieved_profile = db_session.get(BaselineProfileDB, profile.id)
    assert retrieved_profile is not None
    assert retrieved_profile.id == profile.id

    retrieved_version = repo.get_by_id(v1.version_id)
    assert retrieved_version is not None
    assert retrieved_version.id == v1.version_id
