"""Unit tests for Phase 7 Baseline Versioning & Lineage (Tests 43-50).

Rules tested:
- 43. Initial baseline version gets version number 1 and parent_version_id = None
- 44. Child version increments version number
- 45. Parent version ID preserved in child
- 46. Lineage reconstruction
- 47. Statistics preservation
- 48. Source observations preserved
- 49. Same statistics check
- 50. Deterministic versioning
"""

import math
from datetime import datetime, timezone
from uuid import uuid4
import pytest

from engine.learning.models import (
    BaselineStatistics,
    BaselineUpdateProposal,
    BaselineVersion,
)
from engine.learning.versioning import BaselineVersionManager


@pytest.fixture
def manager() -> BaselineVersionManager:
    return BaselineVersionManager()


@pytest.fixture
def approved_proposal_v1() -> BaselineUpdateProposal:
    return BaselineUpdateProposal(
        site_id="SITE-ALPHA",
        parameter="water_level",
        previous_statistics=BaselineStatistics(
            sample_count=0,
            mean=0.0,
            standard_deviation=0.0,
            minimum=0.0,
            maximum=0.0,
        ),
        proposed_statistics=BaselineStatistics(
            sample_count=4,
            mean=13.0,
            standard_deviation=math.sqrt(5.0),
            minimum=10.0,
            maximum=16.0,
        ),
        previous_sample_count=0,
        proposed_sample_count=4,
        added_sample_count=4,
        source_observation_ids=[uuid4(), uuid4(), uuid4(), uuid4()],
        status="APPROVED",
        rejection_reasons=[],
        created_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def approved_proposal_v2() -> BaselineUpdateProposal:
    return BaselineUpdateProposal(
        site_id="SITE-ALPHA",
        parameter="water_level",
        previous_statistics=BaselineStatistics(
            sample_count=4,
            mean=13.0,
            standard_deviation=math.sqrt(5.0),
            minimum=10.0,
            maximum=16.0,
        ),
        proposed_statistics=BaselineStatistics(
            sample_count=6,
            mean=15.0,
            standard_deviation=math.sqrt(35.0 / 3.0),
            minimum=10.0,
            maximum=20.0,
        ),
        previous_sample_count=4,
        proposed_sample_count=6,
        added_sample_count=2,
        source_observation_ids=[uuid4(), uuid4()],
        status="APPROVED",
        rejection_reasons=[],
        created_at=datetime.now(timezone.utc),
    )


def test_43_first_version_number(manager: BaselineVersionManager, approved_proposal_v1: BaselineUpdateProposal):
    """Initial baseline version has version_number = 1 and parent_version_id = None."""
    v1 = manager.create_version(approved_proposal_v1, parent_version=None)
    assert v1.version_number == 1
    assert v1.parent_version_id is None
    assert v1.site_id == "SITE-ALPHA"
    assert v1.parameter == "water_level"


def test_44_child_version_increments_number(
    manager: BaselineVersionManager,
    approved_proposal_v1: BaselineUpdateProposal,
    approved_proposal_v2: BaselineUpdateProposal,
):
    """Child version increments version_number from parent."""
    v1 = manager.create_version(approved_proposal_v1, parent_version=None)
    v2 = manager.create_version(approved_proposal_v2, parent_version=v1)
    assert v2.version_number == 2


def test_45_parent_version_id_preserved(
    manager: BaselineVersionManager,
    approved_proposal_v1: BaselineUpdateProposal,
    approved_proposal_v2: BaselineUpdateProposal,
):
    """Child version correctly references the parent version_id."""
    v1 = manager.create_version(approved_proposal_v1, parent_version=None)
    v2 = manager.create_version(approved_proposal_v2, parent_version=v1)
    assert v2.parent_version_id == v1.version_id


def test_46_lineage_reconstruction(
    manager: BaselineVersionManager,
    approved_proposal_v1: BaselineUpdateProposal,
    approved_proposal_v2: BaselineUpdateProposal,
):
    """Lineage traces versions from root (v1) to leaf (v3)."""
    v1 = manager.create_version(approved_proposal_v1, parent_version=None)
    v2 = manager.create_version(approved_proposal_v2, parent_version=v1)

    # Create v3 proposal
    prop_v3 = BaselineUpdateProposal(
        site_id="SITE-ALPHA",
        parameter="water_level",
        previous_statistics=v2.statistics,
        proposed_statistics=BaselineStatistics(
            sample_count=8,
            mean=16.0,
            standard_deviation=3.5,
            minimum=10.0,
            maximum=22.0,
        ),
        previous_sample_count=6,
        proposed_sample_count=8,
        added_sample_count=2,
        source_observation_ids=[uuid4(), uuid4()],
        status="APPROVED",
        rejection_reasons=[],
        created_at=datetime.now(timezone.utc),
    )
    v3 = manager.create_version(prop_v3, parent_version=v2)

    lookup = {v1.version_id: v1, v2.version_id: v2, v3.version_id: v3}
    lineage = manager.lineage(v3, lookup=lookup)

    assert lineage == [v1.version_id, v2.version_id, v3.version_id]


def test_47_statistics_preservation(manager: BaselineVersionManager, approved_proposal_v1: BaselineUpdateProposal):
    """Created version preserves exact proposed statistics."""
    v1 = manager.create_version(approved_proposal_v1, parent_version=None)
    assert v1.statistics.sample_count == approved_proposal_v1.proposed_statistics.sample_count
    assert v1.statistics.mean == approved_proposal_v1.proposed_statistics.mean
    assert v1.statistics.standard_deviation == approved_proposal_v1.proposed_statistics.standard_deviation
    assert v1.statistics.minimum == approved_proposal_v1.proposed_statistics.minimum
    assert v1.statistics.maximum == approved_proposal_v1.proposed_statistics.maximum


def test_48_source_observations_preserved(manager: BaselineVersionManager, approved_proposal_v1: BaselineUpdateProposal):
    """Created version preserves exact contributing observation IDs."""
    v1 = manager.create_version(approved_proposal_v1, parent_version=None)
    assert v1.source_observation_ids == approved_proposal_v1.source_observation_ids


def test_49_same_statistics_check(
    manager: BaselineVersionManager,
    approved_proposal_v1: BaselineUpdateProposal,
    approved_proposal_v2: BaselineUpdateProposal,
):
    """same_statistics accurately compares baseline distributions."""
    v1_a = manager.create_version(approved_proposal_v1, parent_version=None)
    v1_b = manager.create_version(approved_proposal_v1, parent_version=None)
    v2 = manager.create_version(approved_proposal_v2, parent_version=v1_a)

    assert manager.same_statistics(v1_a, v1_b) is True
    assert manager.same_statistics(v1_a, v2) is False


def test_50_deterministic_versioning(manager: BaselineVersionManager, approved_proposal_v1: BaselineUpdateProposal):
    """Unapproved proposals raise ValueError."""
    unapproved = approved_proposal_v1.model_copy(update={"status": "PROPOSED"})
    with pytest.raises(ValueError, match="must be APPROVED"):
        manager.create_version(unapproved)
