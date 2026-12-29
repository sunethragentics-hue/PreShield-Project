"""PRE-SHIELD Phase 6 Deterministic Demonstration.

Demonstrates:
- Phase A: S0 -> INFO -> CONSOLE
- Phase B: S3 -> WARNING -> CONSOLE, EMAIL
- Phase C: S5 -> CRITICAL -> CONSOLE, EMAIL, SMS
- Phase D: Suppression of duplicate S5 alert within 15 minutes
- Phase E: In-memory multi-channel dispatch of S5 alert
- Phase F: Analytical traceability linking DecisionExplanation, RAI, AWE, and Evidence
- Phase G: Zero new intelligence verification (no forbidden fields)
- Phase H: Architectural AST isolation of engine/alerts/

Prototype Disclaimer:
Phase 6 is an alert and notification orchestration foundation. It translates
existing synthetic analytical outputs into structured alert events and simulates
local delivery. It does NOT constitute real-world flood warning, emergency instructions,
evacuation orders, or public disaster broadcasting.
"""

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
from uuid import UUID, uuid4

# Ensure project root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.app.models.observation import ParameterType

from engine.alerts.builder import AlertBuilder
from engine.alerts.dispatcher import InMemoryNotificationDispatcher, NotificationOrchestrator
from engine.alerts.models import (
    AlertEvent,
    AlertSeverity,
    AlertStatus,
    NotificationChannel,
)
from engine.alerts.policy import NotificationPolicy
from engine.alerts.service import AlertService
from engine.alerts.suppression import AlertSuppression
from engine.decision.models import AWEAssessment, AWEStatus, RAIAssessment
from engine.explanation.models import DecisionExplanation, EvidenceTrace
from engine.features.evidence import EvidenceSnapshot
from engine.features.models import TemporalFeature, TrendDirection
from engine.state.models import StateAssessment, StateLevel


def make_demo_evidence(
    site_id: str,
    timestamp: datetime,
    anomaly_count: int = 0,
    anomalous_parameters: list[ParameterType] | None = None,
    rising: bool = False,
) -> EvidenceSnapshot:
    rainfall_feat = None
    if rising:
        rainfall_feat = TemporalFeature(
            site_id=site_id,
            parameter=ParameterType.RAINFALL,
            window_start=timestamp - timedelta(minutes=30),
            window_end=timestamp,
            sample_count=6,
            mean=35.0,
            minimum=15.0,
            maximum=55.0,
            absolute_change=40.0,
            rate_of_change=1.33,
            trend_direction=TrendDirection.RISING,
            anomaly_count=anomaly_count,
            anomaly_ratio=0.5,
        )

    return EvidenceSnapshot(
        site_id=site_id,
        timestamp=timestamp,
        rainfall_feature=rainfall_feat,
        available_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE],
        missing_parameters=[],
        coverage_ratio=1.0,
        anomaly_count=anomaly_count,
        anomalous_parameters=anomalous_parameters or [],
    )


def make_demo_state(
    site_id: str,
    state: StateLevel,
    timestamp: datetime,
    previous_state: StateLevel | None = None,
) -> StateAssessment:
    return StateAssessment(
        site_id=site_id,
        timestamp=timestamp,
        state=state,
        previous_state=previous_state,
        state_changed=previous_state is not None and previous_state != state,
        evidence_coverage=1.0,
        anomaly_count=0 if state in (StateLevel.S0, StateLevel.S1) else 2,
        anomalous_parameters=[] if state in (StateLevel.S0, StateLevel.S1) else [ParameterType.RAINFALL],
        supporting_reasons=[f"Deterministic demonstration state {state.value} assessment."],
    )


def run_demo() -> None:
    print("=" * 60)
    print("PRE-SHIELD PHASE 6 DETERMINISTIC DEMONSTRATION")
    print("=" * 60)
    print("Prototype Disclaimer:")
    print("  Phase 6 coordinates synthetic alert events and simulates local")
    print("  delivery. It does NOT constitute real-world flood warning, emergency")
    print("  instructions, evacuation orders, or public disaster broadcasting.\n")

    base_time = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    site_id = "SITE_DEMO_01"
    builder = AlertBuilder()
    policy = NotificationPolicy()
    service = AlertService()

    # ------------------------------------------------------------
    # PHASE A — S0 Evaluation
    # ------------------------------------------------------------
    print("--- PHASE A: State S0 Evaluation ---")
    state_s0 = make_demo_state(site_id, StateLevel.S0, base_time)
    ev_s0 = make_demo_evidence(site_id, base_time, anomaly_count=0)
    alert_s0 = builder.build(state_s0, ev_s0)

    print(f"  State:               {alert_s0.state.value}")
    print(f"  Severity:            {alert_s0.severity.value}")
    print(f"  Channels:            {[c.value for c in alert_s0.notification_channels]}")
    assert alert_s0.state == StateLevel.S0
    assert alert_s0.severity == AlertSeverity.INFO
    assert alert_s0.notification_channels == [NotificationChannel.CONSOLE]
    print("  Phase A Verified: S0 -> INFO -> [CONSOLE]\n")

    # ------------------------------------------------------------
    # PHASE B — S3 Evaluation
    # ------------------------------------------------------------
    print("--- PHASE B: State S3 Evaluation ---")
    t_s3 = base_time + timedelta(minutes=15)
    state_s3 = make_demo_state(site_id, StateLevel.S3, t_s3, previous_state=StateLevel.S2)
    ev_s3 = make_demo_evidence(
        site_id,
        t_s3,
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
        rising=True,
    )
    alert_s3 = builder.build(state_s3, ev_s3)

    print(f"  State:               {alert_s3.state.value}")
    print(f"  Severity:            {alert_s3.severity.value}")
    print(f"  Channels:            {[c.value for c in alert_s3.notification_channels]}")
    assert alert_s3.state == StateLevel.S3
    assert alert_s3.severity == AlertSeverity.WARNING
    assert alert_s3.notification_channels == [NotificationChannel.CONSOLE, NotificationChannel.EMAIL]
    print("  Phase B Verified: S3 -> WARNING -> [CONSOLE, EMAIL]\n")

    # ------------------------------------------------------------
    # PHASE C — S5 Evaluation
    # ------------------------------------------------------------
    print("--- PHASE C: State S5 Evaluation ---")
    t_s5 = base_time + timedelta(minutes=30)
    state_s5 = make_demo_state(site_id, StateLevel.S5, t_s5, previous_state=StateLevel.S4)
    ev_s5 = make_demo_evidence(
        site_id,
        t_s5,
        anomaly_count=4,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
        rising=True,
    )

    # Attach RAI, AWE, and DecisionExplanation
    expl_id = uuid4()
    rai = RAIAssessment(
        site_id=site_id,
        state=StateLevel.S5,
        evidence_coverage=1.0,
        anomaly_ratio=0.67,
        rising_parameter_count=2,
        anomalous_parameter_count=2,
        rai_score=0.95,
        confidence=1.0,
        reasons=["Severe worsening trends"],
    )
    awe = AWEAssessment(
        site_id=site_id,
        state=StateLevel.S5,
        rai_score=0.95,
        estimated_window_minutes=12.5,
        confidence=1.0,
        status=AWEStatus.ESTIMATED,
        reasons=["S5 critical compressed window"],
    )
    expl = DecisionExplanation(
        explanation_id=expl_id,
        site_id=site_id,
        timestamp=t_s5,
        state=StateLevel.S5,
        previous_state=StateLevel.S4,
        state_changed=True,
        evidence_coverage=1.0,
        anomaly_count=4,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
        rising_parameters=[ParameterType.RAINFALL],
        falling_parameters=[],
        stable_parameters=[],
        rai_score=0.95,
        rai_confidence=1.0,
        awe_status="ESTIMATED",
        awe_estimated_minutes=12.5,
        primary_rationale="Severe multi-sensor critical conditions.",
        factors=[],
        trace=EvidenceTrace(observation_ids=[], parameters=[ParameterType.RAINFALL], anomaly_count=4, coverage_ratio=1.0),
    )

    alert_s5 = builder.build(
        state_assessment=state_s5,
        evidence_snapshot=ev_s5,
        explanation=expl,
        rai_assessment=rai,
        awe_assessment=awe,
    )

    print(f"  State:               {alert_s5.state.value}")
    print(f"  Severity:            {alert_s5.severity.value}")
    print(f"  Channels:            {[c.value for c in alert_s5.notification_channels]}")
    print(f"  RAI Score:           {alert_s5.rai_score}")
    print(f"  AWE Window:          {alert_s5.awe_estimated_minutes} min")
    print(f"  Explanation ID:      {alert_s5.explanation_id}")
    assert alert_s5.state == StateLevel.S5
    assert alert_s5.severity == AlertSeverity.CRITICAL
    assert alert_s5.notification_channels == [
        NotificationChannel.CONSOLE,
        NotificationChannel.EMAIL,
        NotificationChannel.SMS,
    ]
    print("  Phase C Verified: S5 -> CRITICAL -> [CONSOLE, EMAIL, SMS]\n")

    # ------------------------------------------------------------
    # PHASE D — Suppression
    # ------------------------------------------------------------
    print("--- PHASE D: Deduplication / Suppression ---")
    # Simulate first dispatched alert
    first_alert = AlertEvent(
        site_id=site_id,
        timestamp=t_s5,
        state=StateLevel.S5,
        severity=AlertSeverity.CRITICAL,
        status=AlertStatus.DISPATCHED,
        title="PRE-SHIELD State S5",
        message="Critical alert",
        primary_rationale="Initial critical dispatch",
        evidence_coverage=1.0,
        anomaly_count=4,
    )

    # Second identical alert 5 minutes later
    second_alert = service.create_alert(
        state_assessment=make_demo_state(site_id, StateLevel.S5, t_s5 + timedelta(minutes=5), previous_state=StateLevel.S5),
        evidence_snapshot=ev_s5,
        previous_alert=first_alert,
    )

    print(f"  First Alert Status:  {first_alert.status.value}")
    print(f"  Second Alert Status: {second_alert.status.value}")
    assert second_alert.status == AlertStatus.SUPPRESSED
    suppression_reason = AlertSuppression().get_suppression_reason(second_alert, first_alert)
    print(f"  Suppression Reason:  {suppression_reason}")
    print("  Phase D Verified: Duplicate S5 alert suppressed within 15 min.\n")

    # ------------------------------------------------------------
    # PHASE E — Dispatch
    # ------------------------------------------------------------
    print("--- PHASE E: In-Memory Multi-Channel Dispatch ---")
    in_memory = InMemoryNotificationDispatcher()
    orchestrator = NotificationOrchestrator(
        dispatchers={
            NotificationChannel.CONSOLE: in_memory,
            NotificationChannel.EMAIL: in_memory,
            NotificationChannel.SMS: in_memory,
        }
    )
    recipients = {
        NotificationChannel.CONSOLE: "operator-desk-1",
        NotificationChannel.EMAIL: "emergency-ops@basin.local",
        NotificationChannel.SMS: "+15550199",
    }
    dispatch_result = orchestrator.dispatch_alert(alert_s5, recipients=recipients)

    print(f"  Overall Status:      {dispatch_result.overall_status.value}")
    print(f"  Successful Channels: {[c.value for c in dispatch_result.successful_channels]}")
    print(f"  Failed Channels:     {[c.value for c in dispatch_result.failed_channels]}")
    print(f"  Delivery Attempts:   {len(dispatch_result.attempts)}")
    for attempt in dispatch_result.attempts:
        print(f"    - [{attempt.channel.value}] -> {attempt.recipient} ({attempt.status.value})")

    assert dispatch_result.overall_status == AlertStatus.DISPATCHED
    assert dispatch_result.successful_channels == [
        NotificationChannel.CONSOLE,
        NotificationChannel.EMAIL,
        NotificationChannel.SMS,
    ]
    assert len(dispatch_result.attempts) == 3
    print("  Phase E Verified: 3 channels successfully dispatched with in-memory adapters.\n")

    # ------------------------------------------------------------
    # PHASE F — Traceability
    # ------------------------------------------------------------
    print("--- PHASE F: Decision Traceability ---")
    print(f"  Alert Explanation ID:      {alert_s5.explanation_id}")
    print(f"  Source Explanation ID:     {expl.explanation_id}")
    print(f"  Alert Site ID:             {alert_s5.site_id}")
    print(f"  Alert State:               {alert_s5.state.value}")
    print(f"  Alert Coverage:            {alert_s5.evidence_coverage}")
    print(f"  Alert Anomaly Count:       {alert_s5.anomaly_count}")
    print(f"  Alert Anomalous Channels:  {[p.value for p in alert_s5.anomalous_parameters]}")
    print(f"  Alert Rising Channels:     {[p.value for p in alert_s5.rising_parameters]}")
    print(f"  Alert RAI Score:           {alert_s5.rai_score}")
    print(f"  Alert AWE Minutes:         {alert_s5.awe_estimated_minutes}")

    assert alert_s5.explanation_id == expl.explanation_id
    assert alert_s5.site_id == state_s5.site_id
    assert alert_s5.state == state_s5.state
    assert alert_s5.evidence_coverage == ev_s5.coverage_ratio
    assert alert_s5.anomaly_count == ev_s5.anomaly_count
    assert alert_s5.anomalous_parameters == ev_s5.anomalous_parameters
    assert alert_s5.rai_score == rai.rai_score
    assert alert_s5.awe_estimated_minutes == awe.estimated_window_minutes
    print("  Phase F Verified: Traceability links match analytical sources exactly.\n")

    # ------------------------------------------------------------
    # PHASE G — Zero New Intelligence Verification
    # ------------------------------------------------------------
    print("--- PHASE G: Zero New Intelligence Verification ---")
    alert_fields = set(alert_s5.model_dump().keys())
    forbidden_analytical_fields = [
        "risk_score",
        "hazard_score",
        "probability",
        "flood_probability",
        "action_window_prediction",
        "anomaly_score",
    ]
    for forbidden in forbidden_analytical_fields:
        assert forbidden not in alert_fields, f"Forbidden field '{forbidden}' found in AlertEvent!"
        print(f"  Verified absent:           '{forbidden}'")
    print("  Phase G Verified: Zero new intelligence or emergency fields exist.\n")

    # ------------------------------------------------------------
    # PHASE H — Architectural AST Isolation
    # ------------------------------------------------------------
    print("--- PHASE H: Architectural AST Isolation Scan ---")
    root_dir = Path(__file__).resolve().parent.parent.parent
    alerts_dir = root_dir / "engine" / "alerts"
    forbidden_modules = [
        "sqlalchemy",
        "psycopg",
        "psycopg2",
        "fastapi",
        "requests",
        "httpx",
        "simulator",
    ]

    for py_file in alerts_dir.glob("*.py"):
        with open(py_file, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root_name = alias.name.split(".")[0]
                    assert root_name not in forbidden_modules, f"Forbidden import '{alias.name}' in {py_file.name}"
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root_name = node.module.split(".")[0]
                    assert root_name not in forbidden_modules, f"Forbidden import '{node.module}' in {py_file.name}"

    print(f"  Scanned {len(list(alerts_dir.glob('*.py')))} files in engine/alerts/")
    print(f"  Verified 0 forbidden imports across: {', '.join(forbidden_modules)}")
    print("  Phase H Verified: Complete architectural decoupling confirmed.\n")

    print("=" * 60)
    print("Alert construction")
    print("Severity mapping")
    print("Notification channel selection")
    print("Suppression")
    print("Dispatch")
    print("Traceability")
    print("Zero-intelligence verification")
    print("Architectural isolation")
    print("=" * 60)
    print("ALL PHASE 6 DEMONSTRATION ASSERTIONS VERIFIED SUCCESSFULLY!")
    print("=" * 60)


if __name__ == "__main__":
    run_demo()
    sys.exit(0)
