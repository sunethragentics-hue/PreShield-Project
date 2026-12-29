"""Unit tests for Phase 7 Baseline Approval Policy (Tests 36-42).

Rules tested:
- 36. Valid proposal approved
- 37. Empty proposal rejected
- 38. Non-increasing sample count rejected
- 39. Non-finite statistics rejected
- 40. Invalid min/mean/max bounds rejected
- 41. Negative standard deviation rejected
- 42. Deterministic approval
"""

import math
from datetime import datetime, timezone
from uuid import uuid4
import pytest

from engine.learning.approval import BaselineApprovalPolicy
from engine.learning.models import BaselineStatistics, BaselineUpdateProposal


@pytest.fixture
def policy() -> BaselineApprovalPolicy:
    return BaselineApprovalPolicy()


@pytest.fixture
def sample_proposal() -> BaselineUpdateProposal:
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
        status="PROPOSED",
        created_at=datetime.now(timezone.utc),
    )


def test_36_valid_proposal_approved(policy: BaselineApprovalPolicy, sample_proposal: BaselineUpdateProposal):
    """Valid proposal meeting all criteria is approved."""
    approved = policy.approve(sample_proposal)
    assert approved.status == "APPROVED"
    assert approved.rejection_reasons == []


def test_37_empty_proposal_rejected(policy: BaselineApprovalPolicy, sample_proposal: BaselineUpdateProposal):
    """Proposal with zero added samples is rejected."""
    bad_proposal = BaselineUpdateProposal.model_construct(
        proposal_id=sample_proposal.proposal_id,
        site_id=sample_proposal.site_id,
        parameter=sample_proposal.parameter,
        previous_statistics=sample_proposal.previous_statistics,
        proposed_statistics=sample_proposal.previous_statistics,
        previous_sample_count=4,
        proposed_sample_count=4,
        added_sample_count=0,
        source_observation_ids=[],
        status="PROPOSED",
        rejection_reasons=[],
        created_at=datetime.now(timezone.utc),
    )

    result = policy.approve(bad_proposal)
    assert result.status == "REJECTED"
    assert any("no new eligible observation samples" in r for r in result.rejection_reasons)


def test_38_non_increasing_sample_count_rejected(policy: BaselineApprovalPolicy, sample_proposal: BaselineUpdateProposal):
    """Proposal where proposed_sample_count <= previous_sample_count is rejected."""
    bad_proposal = BaselineUpdateProposal.model_construct(
        proposal_id=sample_proposal.proposal_id,
        site_id=sample_proposal.site_id,
        parameter=sample_proposal.parameter,
        previous_statistics=sample_proposal.previous_statistics,
        proposed_statistics=sample_proposal.proposed_statistics,
        previous_sample_count=4,
        proposed_sample_count=4,  # Equal to previous
        added_sample_count=1,
        source_observation_ids=[uuid4()],
        status="PROPOSED",
        rejection_reasons=[],
        created_at=datetime.now(timezone.utc),
    )

    result = policy.approve(bad_proposal)
    assert result.status == "REJECTED"
    assert any("must exceed previous sample count" in r for r in result.rejection_reasons)


def test_39_non_finite_statistics_rejected(policy: BaselineApprovalPolicy, sample_proposal: BaselineUpdateProposal):
    """Proposal with NaN or inf in statistics is rejected."""
    bad_stats = BaselineStatistics(
        sample_count=6,
        mean=float("nan"),
        standard_deviation=2.0,
        minimum=10.0,
        maximum=20.0,
    )
    bad_proposal = BaselineUpdateProposal.model_construct(
        proposal_id=sample_proposal.proposal_id,
        site_id=sample_proposal.site_id,
        parameter=sample_proposal.parameter,
        previous_statistics=sample_proposal.previous_statistics,
        proposed_statistics=bad_stats,
        previous_sample_count=sample_proposal.previous_sample_count,
        proposed_sample_count=sample_proposal.proposed_sample_count,
        added_sample_count=sample_proposal.added_sample_count,
        source_observation_ids=sample_proposal.source_observation_ids,
        status="PROPOSED",
        rejection_reasons=[],
        created_at=datetime.now(timezone.utc),
    )

    result = policy.approve(bad_proposal)
    assert result.status == "REJECTED"
    assert any("non-finite" in r for r in result.rejection_reasons)


def test_40_invalid_min_mean_max_bounds_rejected(policy: BaselineApprovalPolicy, sample_proposal: BaselineUpdateProposal):
    """Proposal where min > mean or mean > max is rejected."""
    # Case 1: min > mean
    bad_stats1 = BaselineStatistics(
        sample_count=6,
        mean=12.0,
        standard_deviation=2.0,
        minimum=15.0,  # min > mean
        maximum=20.0,
    )
    bad_proposal1 = BaselineUpdateProposal.model_construct(
        proposal_id=sample_proposal.proposal_id,
        site_id=sample_proposal.site_id,
        parameter=sample_proposal.parameter,
        previous_statistics=sample_proposal.previous_statistics,
        proposed_statistics=bad_stats1,
        previous_sample_count=sample_proposal.previous_sample_count,
        proposed_sample_count=sample_proposal.proposed_sample_count,
        added_sample_count=sample_proposal.added_sample_count,
        source_observation_ids=sample_proposal.source_observation_ids,
        status="PROPOSED",
        rejection_reasons=[],
        created_at=datetime.now(timezone.utc),
    )

    result1 = policy.approve(bad_proposal1)
    assert result1.status == "REJECTED"
    assert any("distribution bounds violated" in r for r in result1.rejection_reasons)

    # Case 2: mean > max
    bad_stats2 = BaselineStatistics(
        sample_count=6,
        mean=25.0,  # mean > max
        standard_deviation=2.0,
        minimum=10.0,
        maximum=20.0,
    )
    bad_proposal2 = BaselineUpdateProposal.model_construct(
        proposal_id=sample_proposal.proposal_id,
        site_id=sample_proposal.site_id,
        parameter=sample_proposal.parameter,
        previous_statistics=sample_proposal.previous_statistics,
        proposed_statistics=bad_stats2,
        previous_sample_count=sample_proposal.previous_sample_count,
        proposed_sample_count=sample_proposal.proposed_sample_count,
        added_sample_count=sample_proposal.added_sample_count,
        source_observation_ids=sample_proposal.source_observation_ids,
        status="PROPOSED",
        rejection_reasons=[],
        created_at=datetime.now(timezone.utc),
    )

    result2 = policy.approve(bad_proposal2)
    assert result2.status == "REJECTED"
    assert any("distribution bounds violated" in r for r in result2.rejection_reasons)


def test_41_negative_standard_deviation_rejected(policy: BaselineApprovalPolicy, sample_proposal: BaselineUpdateProposal):
    """Proposal with negative standard deviation is rejected."""
    bad_stats = BaselineStatistics.model_construct(
        sample_count=6,
        mean=15.0,
        standard_deviation=-1.5,
        minimum=10.0,
        maximum=20.0,
    )
    bad_proposal = BaselineUpdateProposal.model_construct(
        proposal_id=sample_proposal.proposal_id,
        site_id=sample_proposal.site_id,
        parameter=sample_proposal.parameter,
        previous_statistics=sample_proposal.previous_statistics,
        proposed_statistics=bad_stats,
        previous_sample_count=sample_proposal.previous_sample_count,
        proposed_sample_count=sample_proposal.proposed_sample_count,
        added_sample_count=sample_proposal.added_sample_count,
        source_observation_ids=sample_proposal.source_observation_ids,
        status="PROPOSED",
        rejection_reasons=[],
        created_at=datetime.now(timezone.utc),
    )

    result = policy.approve(bad_proposal)
    assert result.status == "REJECTED"
    assert any("cannot be negative" in r for r in result.rejection_reasons)


def test_42_deterministic_approval(policy: BaselineApprovalPolicy, sample_proposal: BaselineUpdateProposal):
    """Approval produces identical result across multiple consecutive executions."""
    result1 = policy.approve(sample_proposal)
    result2 = policy.approve(sample_proposal)

    assert result1.status == result2.status
    assert result1.rejection_reasons == result2.rejection_reasons
    assert result1.model_dump() == result2.model_dump()
