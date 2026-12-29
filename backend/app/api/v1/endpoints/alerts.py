"""API endpoints for PRE-SHIELD alerts and notification orchestration."""

from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict, Field

from engine.alerts.dispatcher import InMemoryNotificationDispatcher, NotificationOrchestrator
from engine.alerts.models import AlertEvent, NotificationChannel, NotificationResult
from engine.alerts.service import AlertService
from engine.decision.models import AWEAssessment, RAIAssessment
from engine.explanation.models import DecisionExplanation
from engine.features.evidence import EvidenceSnapshot
from engine.state.models import StateAssessment

router = APIRouter()


class AlertCreateRequest(BaseModel):
    """Request payload for constructing an AlertEvent with deduplication evaluation."""

    state_assessment: StateAssessment = Field(
        ...,
        description="Hazard state assessment from Phase 4C StateEngine.",
    )
    evidence_snapshot: EvidenceSnapshot = Field(
        ...,
        description="Multi-sensor evidence snapshot from Phase 4B EvidenceAggregator.",
    )
    explanation: DecisionExplanation | None = Field(
        default=None,
        description="Optional decision explanation from Phase 4E DecisionExplanationBuilder.",
    )
    rai_assessment: RAIAssessment | None = Field(
        default=None,
        description="Optional evaluated synthetic RAI assessment from Phase 4D.",
    )
    awe_assessment: AWEAssessment | None = Field(
        default=None,
        description="Optional evaluated synthetic AWE assessment from Phase 4D.",
    )
    previous_alert: AlertEvent | None = Field(
        default=None,
        description="Optional previous alert event for deduplication/suppression evaluation.",
    )

    model_config = ConfigDict(extra="forbid")


class DispatchAlertRequest(BaseModel):
    """Request payload for dispatching an AlertEvent across configured channels."""

    alert: AlertEvent = Field(
        ...,
        description="AlertEvent to dispatch.",
    )
    recipients: dict[NotificationChannel, str] | None = Field(
        default=None,
        description="Optional mapping of channels to recipient addresses.",
    )

    model_config = ConfigDict(extra="forbid")


@router.post(
    "/create",
    response_model=AlertEvent,
    status_code=status.HTTP_200_OK,
    summary="Create Alert Event",
    description=(
        "Translates upstream analytical outputs into a structured AlertEvent and evaluates "
        "notification deduplication / suppression rules. Performs zero database writes "
        "and zero external network calls."
    ),
)
def create_alert(request: AlertCreateRequest) -> AlertEvent:
    """Build a deterministic AlertEvent with zero database persistence."""
    service = AlertService()
    return service.create_alert(
        state_assessment=request.state_assessment,
        evidence_snapshot=request.evidence_snapshot,
        explanation=request.explanation,
        rai_assessment=request.rai_assessment,
        awe_assessment=request.awe_assessment,
        previous_alert=request.previous_alert,
    )


@router.post(
    "/dispatch",
    response_model=NotificationResult,
    status_code=status.HTTP_200_OK,
    summary="Dispatch Alert Event",
    description=(
        "Dispatches an AlertEvent across its selected channels using local / in-memory adapters. "
        "Performs zero external network requests and zero database persistence."
    ),
)
def dispatch_alert(request: DispatchAlertRequest) -> NotificationResult:
    """Simulate dispatch of an AlertEvent using local in-memory delivery adapters."""
    in_memory = InMemoryNotificationDispatcher()
    orchestrator = NotificationOrchestrator(
        dispatchers={
            NotificationChannel.CONSOLE: in_memory,
            NotificationChannel.EMAIL: in_memory,
            NotificationChannel.SMS: in_memory,
        }
    )
    service = AlertService(orchestrator=orchestrator)
    return service.process_alert(
        alert=request.alert,
        recipients=request.recipients,
    )
