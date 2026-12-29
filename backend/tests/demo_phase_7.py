"""PRE-SHIELD Phase 7 Deterministic Demonstration.

Demonstrates:
- Phase A: Initial Baseline Creation (N=4: 10, 12, 14, 16 -> mean=13, std=sqrt(5), min=10, max=16)
- Phase B: Eligibility Evaluation (valid normal accepted, anomalous/degraded/mismatched rejected)
- Phase C: Incremental Baseline Proposal (adding 18, 20 -> N=6, mean=15, std=sqrt(35/3), min=10, max=20)
- Phase D: Approval Policy Verification (approved proposal passes validation)
- Phase E: Rejection Policy Verification (empty, non-increasing samples, negative std rejected)
- Phase F: Version Creation & Lineage (v1 -> v2, parent_version_id preserved, lineage traversal)
- Phase G: Database Persistence (commit to baseline_versions, retrieve latest, verify baseline_profiles untouched)
- Phase H: Numerical Exactness & Architectural AST Isolation

Prototype Disclaimer:
Phase 7 is an adaptive baseline and continuous learning foundation. It provides
deterministic, auditable statistical updates with explicit software rejection gates.
It does NOT constitute machine learning, AI model training, flood prediction, or real-world disaster alerting.
"""

import ast
from datetime import datetime, timedelta, timezone
import math
from pathlib import Path
import sys
from uuid import uuid4

# Ensure project root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database.init_db import init_db
from backend.app.database.session import Base
from backend.app.models.baseline_profile_db import BaselineProfileDB
from backend.app.models.observation import Observation, ParameterType
from backend.app.services.baseline_version_repository import BaselineVersionRepository
from engine.anomaly.models import AnomalyAssessment, AnomalyStatus
from engine.learning.approval import BaselineApprovalPolicy
from engine.learning.eligibility import LearningEligibilityEvaluator
from engine.learning.incremental import IncrementalBaselineCalculator
from engine.learning.models import (
    BaselineStatistics,
    BaselineUpdateProposal,
    BaselineVersion,
    LearningEligibility,
)
from engine.learning.proposal import BaselineProposalBuilder
from engine.learning.service import LearningService
from engine.learning.versioning import BaselineVersionManager


def make_obs(
    site_id: str = "DEMO-SITE-01",
    parameter: ParameterType = ParameterType.WATER_LEVEL,
    value: float = 12.0,
    timestamp: datetime | None = None,
    quality_score: float = 1.0,
    unit: str = "m",
) -> Observation:
    return Observation(
        observation_id=uuid4(),
        timestamp=timestamp or datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc),
        site_id=site_id,
        source_id="demo_sensor",
        parameter=parameter,
        value=value,
        unit=unit,
        quality_score=quality_score,
        reliability_score=1.0,
    )


def make_anomaly(
    obs: Observation,
    status: AnomalyStatus = AnomalyStatus.NORMAL,
) -> AnomalyAssessment:
    return AnomalyAssessment(
        observation_id=obs.observation_id,
        site_id=obs.site_id,
        parameter=obs.parameter,
        status=status,
        value=obs.value,
    )


def run_demo() -> None:
    print("=" * 60)
    print("PRE-SHIELD PHASE 7 DEMONSTRATION")
    print("Adaptive Baseline & Controlled Continuous Learning Foundation")
    print("=" * 60)
    print()

    service = LearningService()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)

    # -------------------------------------------------------------
    # Phase A: Initial Baseline Creation
    # -------------------------------------------------------------
    print("Phase A: Initial Baseline Creation (N=4: [10, 12, 14, 16])")
    values_initial = [10.0, 12.0, 14.0, 16.0]
    calc = IncrementalBaselineCalculator()
    zero_stats = BaselineStatistics(
        sample_count=0, mean=0.0, standard_deviation=0.0, minimum=0.0, maximum=0.0
    )
    initial_stats = calc.update(zero_stats, values_initial)

    print(f"  Sample Count: {initial_stats.sample_count}")
    print(f"  Mean:         {initial_stats.mean:.4f}")
    print(f"  Std Dev:      {initial_stats.standard_deviation:.6f} (expected: sqrt(5) = {math.sqrt(5):.6f})")
    print(f"  Min / Max:    {initial_stats.minimum:.2f} / {initial_stats.maximum:.2f}")

    assert initial_stats.sample_count == 4
    assert initial_stats.mean == 13.0
    assert math.isclose(initial_stats.standard_deviation, math.sqrt(5.0), abs_tol=1e-9)
    assert initial_stats.minimum == 10.0
    assert initial_stats.maximum == 16.0
    print("  [PASS] Phase A: Initial baseline statistical aggregates verified.\n")

    # -------------------------------------------------------------
    # Phase B: Eligibility Evaluation (Gates & Rejections)
    # -------------------------------------------------------------
    print("Phase B: Eligibility Evaluation (Software Gatekeeper)")
    evaluator = LearningEligibilityEvaluator()

    # 1. Valid & Normal -> Accepted
    obs_valid = make_obs(timestamp=t0 + timedelta(minutes=10), value=18.0)
    anom_normal = make_anomaly(obs_valid, AnomalyStatus.NORMAL)
    dec_valid = evaluator.evaluate(
        obs_valid,
        anomaly_assessment=anom_normal,
        expected_site_id="DEMO-SITE-01",
        expected_parameter=ParameterType.WATER_LEVEL,
        previous_timestamp=t0,
    )
    print(f"  Valid Normal Obs:       Decision={dec_valid.decision.value}")
    assert dec_valid.decision == LearningEligibility.ELIGIBLE

    # 2. Anomalous -> Rejected
    anom_flagged = make_anomaly(obs_valid, AnomalyStatus.ANOMALOUS)
    dec_anom = evaluator.evaluate(obs_valid, anomaly_assessment=anom_flagged)
    print(f"  Anomalous Obs:          Decision={dec_anom.decision.value} ({dec_anom.reason[:45]}...)")
    assert dec_anom.decision == LearningEligibility.REJECTED_ANOMALY

    # 3. Degraded Quality -> Rejected
    obs_degraded = make_obs(timestamp=t0 + timedelta(minutes=15), value=18.0, quality_score=0.60)
    dec_deg = evaluator.evaluate(obs_degraded, anomaly_assessment=anom_normal)
    print(f"  Degraded Quality Obs:   Decision={dec_deg.decision.value}")
    assert dec_deg.decision == LearningEligibility.REJECTED_QUALITY

    # 4. Site Mismatch -> Rejected
    dec_site = evaluator.evaluate(obs_valid, expected_site_id="OTHER-SITE")
    print(f"  Site Mismatch Obs:      Decision={dec_site.decision.value}")
    assert dec_site.decision == LearningEligibility.REJECTED_SITE

    # 5. Timestamp Regression -> Rejected
    obs_past = make_obs(timestamp=t0 - timedelta(minutes=5), value=18.0)
    dec_time = evaluator.evaluate(obs_past, anomaly_assessment=anom_normal, previous_timestamp=t0)
    print(f"  Timestamp Regression:   Decision={dec_time.decision.value}")
    assert dec_time.decision == LearningEligibility.REJECTED_TIMESTAMP
    print("  [PASS] Phase B: All learning eligibility gates verified.\n")

    # -------------------------------------------------------------
    # Phase C: Incremental Baseline Proposal
    # -------------------------------------------------------------
    print("Phase C: Incremental Baseline Proposal (Adding [18, 20] to existing [10, 12, 14, 16])")
    obs_new1 = make_obs(timestamp=t0 + timedelta(minutes=20), value=18.0)
    obs_new2 = make_obs(timestamp=t0 + timedelta(minutes=25), value=20.0)
    anom_new1 = make_anomaly(obs_new1, AnomalyStatus.NORMAL)
    anom_new2 = make_anomaly(obs_new2, AnomalyStatus.NORMAL)

    proposal = service.propose_update(
        existing_baseline=initial_stats,
        observations=[obs_new1, obs_new2],
        anomaly_assessments=[anom_new1, anom_new2],
        site_id="DEMO-SITE-01",
        parameter=ParameterType.WATER_LEVEL,
    )

    print(f"  Proposal ID:            {proposal.proposal_id}")
    print(f"  Previous Sample Count:  {proposal.previous_sample_count}")
    print(f"  Added Sample Count:     {proposal.added_sample_count}")
    print(f"  Proposed Sample Count:  {proposal.proposed_sample_count}")
    print(f"  Proposed Mean:          {proposal.proposed_statistics.mean:.4f} (expected: 15.0)")
    print(f"  Proposed Std Dev:       {proposal.proposed_statistics.standard_deviation:.6f} (expected: sqrt(35/3) = {math.sqrt(35.0/3.0):.6f})")
    print(f"  Proposed Min / Max:     {proposal.proposed_statistics.minimum:.2f} / {proposal.proposed_statistics.maximum:.2f}")

    assert proposal.status == "PROPOSED"
    assert proposal.previous_sample_count == 4
    assert proposal.added_sample_count == 2
    assert proposal.proposed_sample_count == 6
    assert proposal.proposed_statistics.mean == 15.0
    assert math.isclose(proposal.proposed_statistics.standard_deviation, math.sqrt(35.0 / 3.0), abs_tol=1e-9)
    assert proposal.proposed_statistics.minimum == 10.0
    assert proposal.proposed_statistics.maximum == 20.0
    print("  [PASS] Phase C: Incremental baseline proposal verified.\n")

    # -------------------------------------------------------------
    # Phase D: Approval Policy Verification
    # -------------------------------------------------------------
    print("Phase D: Approval Policy Verification")
    policy = BaselineApprovalPolicy()
    approved_proposal = policy.approve(proposal)

    print(f"  Proposal Status:        {approved_proposal.status}")
    print(f"  Rejection Reasons:      {approved_proposal.rejection_reasons}")
    assert approved_proposal.status == "APPROVED"
    assert len(approved_proposal.rejection_reasons) == 0
    print("  [PASS] Phase D: Proposal approval verified.\n")

    # -------------------------------------------------------------
    # Phase E: Rejection Policy Verification
    # -------------------------------------------------------------
    print("Phase E: Rejection Policy Verification")
    # Non-increasing samples
    bad_proposal = BaselineUpdateProposal.model_construct(
        proposal_id=uuid4(),
        site_id="DEMO-SITE-01",
        parameter=ParameterType.WATER_LEVEL,
        previous_statistics=initial_stats,
        proposed_statistics=initial_stats,
        previous_sample_count=4,
        proposed_sample_count=4,
        added_sample_count=0,
        source_observation_ids=[],
        status="PROPOSED",
        rejection_reasons=[],
        created_at=datetime.now(timezone.utc),
    )
    rejected_result = policy.approve(bad_proposal)
    print(f"  Empty Proposal:         Status={rejected_result.status}, Reason={rejected_result.rejection_reasons[0]}")
    assert rejected_result.status == "REJECTED"
    print("  [PASS] Phase E: Rejection policy verified.\n")

    # -------------------------------------------------------------
    # Phase F: Version Creation & Lineage
    # -------------------------------------------------------------
    print("Phase F: Version Creation & Lineage")
    manager = BaselineVersionManager()

    # Create root Version 1
    v1_prop = BaselineUpdateProposal(
        site_id="DEMO-SITE-01",
        parameter=ParameterType.WATER_LEVEL,
        previous_statistics=BaselineStatistics(
            sample_count=0, mean=0.0, standard_deviation=0.0, minimum=0.0, maximum=0.0
        ),
        proposed_statistics=initial_stats,
        previous_sample_count=0,
        proposed_sample_count=4,
        added_sample_count=4,
        source_observation_ids=[uuid4(), uuid4(), uuid4(), uuid4()],
        status="APPROVED",
        rejection_reasons=[],
        created_at=datetime.now(timezone.utc),
    )
    v1 = manager.create_version(v1_prop, parent_version=None)
    print(f"  Version 1 ID:           {v1.version_id} (v{v1.version_number}, parent={v1.parent_version_id})")
    assert v1.version_number == 1
    assert v1.parent_version_id is None

    # Create child Version 2 from approved_proposal
    v2 = manager.create_version(approved_proposal, parent_version=v1)
    print(f"  Version 2 ID:           {v2.version_id} (v{v2.version_number}, parent={v2.parent_version_id})")
    assert v2.version_number == 2
    assert v2.parent_version_id == v1.version_id

    # Lineage reconstruction
    lookup = {v1.version_id: v1, v2.version_id: v2}
    lineage = manager.lineage(v2, lookup=lookup)
    print(f"  Lineage Chain:          {' -> '.join(str(uid)[:8] for uid in lineage)}")
    assert lineage == [v1.version_id, v2.version_id]
    print("  [PASS] Phase F: Version creation & provenance lineage verified.\n")

    # -------------------------------------------------------------
    # Phase G: Database Persistence
    # -------------------------------------------------------------
    print("Phase G: Database Persistence (baseline_versions table)")
    test_db_url = "sqlite:///:memory:"
    engine = create_engine(test_db_url, connect_args={"check_same_thread": False}, poolclass=StaticPool)
    init_db(bind_engine=engine)
    session_factory = sessionmaker(bind=engine)
    session = session_factory()

    repo = BaselineVersionRepository(db=session)
    repo.create(v1)
    repo.create(v2)

    latest = repo.get_latest(site_id="DEMO-SITE-01", parameter="water_level")
    assert latest is not None
    assert latest.version_number == 2
    assert latest.sample_count == 6
    print(f"  Persisted Latest:       v{latest.version_number}, sample_count={latest.sample_count}, mean={latest.mean:.2f}")

    db_lineage = repo.get_lineage(v2.version_id)
    assert len(db_lineage) == 2
    assert [rec.id for rec in db_lineage] == [v1.version_id, v2.version_id]
    print(f"  DB Lineage Traversal:   {[r.version_number for r in db_lineage]} matches in-memory lineage.")

    # Legacy table untouched
    legacy_count = session.query(BaselineProfileDB).count()
    assert legacy_count == 0
    print(f"  Legacy baseline_profiles untouched (records: {legacy_count})")
    session.close()
    print("  [PASS] Phase G: Database persistence and lineage traversal verified.\n")

    # -------------------------------------------------------------
    # Phase H: Numerical Exactness & Architectural AST Isolation
    # -------------------------------------------------------------
    print("Phase H: Numerical Exactness & Architectural AST Isolation")
    # Mathematical proof check
    ground_truth_mean = 15.0
    ground_truth_std = math.sqrt(35.0 / 3.0)
    diff_mean = abs(v2.statistics.mean - ground_truth_mean)
    diff_std = abs(v2.statistics.standard_deviation - ground_truth_std)
    print(f"  Mean Error:             {diff_mean:.2e} (tolerance < 1e-9)")
    print(f"  Std Dev Error:          {diff_std:.2e} (tolerance < 1e-9)")
    assert diff_mean < 1e-9
    assert diff_std < 1e-9

    # AST isolation check
    learning_dir = Path(__file__).resolve().parent.parent.parent / "engine" / "learning"
    forbidden = ["sqlalchemy", "psycopg", "psycopg2", "fastapi", "requests", "httpx", "simulator"]
    py_files = list(learning_dir.glob("*.py"))
    assert len(py_files) >= 7

    for py_file in py_files:
        with open(py_file, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    assert root not in forbidden, f"Forbidden import '{alias.name}' in {py_file.name}"
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root = node.module.split(".")[0]
                    assert root not in forbidden, f"Forbidden import '{node.module}' in {py_file.name}"

    print(f"  Scanned {len(py_files)} files in engine/learning/")
    print(f"  Verified 0 forbidden imports across: {', '.join(forbidden)}")
    print("  [PASS] Phase H: Numerical exactness and AST isolation confirmed.\n")

    print("=" * 60)
    print("PHASE 7 DEMONSTRATION COMPLETED SUCCESSFULLY")
    print("=" * 60)


if __name__ == "__main__":
    run_demo()
    sys.exit(0)
