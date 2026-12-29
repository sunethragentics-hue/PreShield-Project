"""Pure analytical orchestration pipeline for PRE-SHIELD hazard evaluation.

Coordinates:
Observation
    ↓
Quality Evaluator
    ↓
Baseline Matching
    ↓
Anomaly Detector
    ↓
Temporal Feature Builder
    ↓
Multi-Sensor Evidence Aggregator
    ↓
State Engine
    ↓
RAI Calculator
    ↓
AWE Estimator
    ↓
Decision Explanation Builder
    ↓
Alert Engine   (Phase 8)
    ↓
Learning Engine  (Phase 8)
    ↓
PipelineResult

Architectural Rules:
- Pure analytical orchestration with zero database writes or external network calls.
- Source-agnostic: accepts Canonical Observation and BaselineProfile objects.
- Does NOT duplicate analytical calculations performed by individual engines.
- Fails deterministically with structured error recording.
"""

from datetime import datetime, timezone
from uuid import uuid4

from backend.app.models.observation import Observation, ParameterType
from engine.alerts.models import AlertEvent
from engine.alerts.service import AlertService
from engine.anomaly.detector import AnomalyDetector
from engine.anomaly.models import AnomalyStatus
from engine.baseline.models import BaselineProfile
from engine.decision.awe import AWEEstimator
from engine.decision.rai import RAICalculator
from engine.disaster.evidence import DisasterEvidenceSnapshot, build_disaster_evidence
from engine.disaster.models import DisasterType
from engine.disaster.profiles import get_disaster_profile
from engine.disaster.rules import evaluate_disaster_state
from engine.disaster.state import DisasterStateAssessment
from engine.explanation.builder import DecisionExplanationBuilder
from engine.features.evidence import EvidenceAggregator, EvidenceSnapshot
from engine.features.temporal import TemporalFeatureBuilder
from engine.learning.models import BaselineUpdateProposal
from engine.learning.service import LearningService
from engine.observability.models import AuditStatus, PipelineStage
from engine.observability.tracer import PipelineTracer
from engine.pipeline.models import PipelineInput, PipelineResult, PipelineStatus, ProcessingSummary
from engine.quality.evaluator import QualityEvaluator
from engine.quality.models import QualityAssessment, QualityStatus
from engine.state.engine import StateEngine
from engine.state.models import StateAssessment, StateLevel
from engine.state.transitions import StateTransitionError


class PREShieldPipeline:
    """Orchestrates the PRE-SHIELD analytical pipeline stages in strict topological order.

    Phase 8 adds alert orchestration and controlled learning proposal integration
    after the decision explanation stage.

    Prototype Disclaimer:
    Orchestrates synthetic analytical modules for software testing and validation.
    Does NOT produce real-world flood forecasts, disaster warnings, evacuation
    instructions, or emergency dispatch orders.
    """

    def __init__(
        self,
        quality_evaluator: type[QualityEvaluator] | None = None,
        anomaly_detector: AnomalyDetector | None = None,
        temporal_feature_builder: TemporalFeatureBuilder | None = None,
        evidence_aggregator: EvidenceAggregator | None = None,
        state_engine: StateEngine | None = None,
        rai_engine: RAICalculator | None = None,
        awe_engine: AWEEstimator | None = None,
        explanation_builder: DecisionExplanationBuilder | None = None,
        alert_service: AlertService | None = None,
        learning_service: LearningService | None = None,
        tracer: PipelineTracer | None = None,
    ) -> None:
        """Initialize pipeline with injected analytical engine components.

        Args:
            quality_evaluator: Evaluator class for observation hygiene checks.
            anomaly_detector: AnomalyDetector instance for z-score deviations.
            temporal_feature_builder: TemporalFeatureBuilder instance for trends.
            evidence_aggregator: EvidenceAggregator instance for multi-sensor synthesis.
            state_engine: StateEngine instance for S0-S5 state transitions.
            rai_engine: RAICalculator instance for synthetic risk/action index.
            awe_engine: AWEEstimator instance for synthetic action window durations.
            explanation_builder: DecisionExplanationBuilder instance for traceability.
            alert_service: AlertService instance for alert event orchestration (Phase 8).
            learning_service: LearningService instance for baseline learning proposals (Phase 8).
            tracer: PipelineTracer instance for execution observability and audit tracing (Phase 9).
        """
        self.quality_evaluator = quality_evaluator or QualityEvaluator
        self.anomaly_detector = anomaly_detector or AnomalyDetector()
        self.temporal_feature_builder = (
            temporal_feature_builder or TemporalFeatureBuilder()
        )
        self.evidence_aggregator = (
            evidence_aggregator
            or EvidenceAggregator(feature_builder=self.temporal_feature_builder)
        )
        self.state_engine = state_engine or StateEngine()
        self.rai_engine = rai_engine or RAICalculator()
        self.awe_engine = awe_engine or AWEEstimator()
        self.explanation_builder = (
            explanation_builder or DecisionExplanationBuilder()
        )
        self.alert_service = alert_service or AlertService()
        self.learning_service = learning_service or LearningService()
        self.tracer = tracer or PipelineTracer()

    def run(
        self,
        observations: list[Observation],
        baselines: list[BaselineProfile],
        site_id: str,
        start_time: datetime,
        end_time: datetime,
        previous_state: StateLevel | str | None = None,
        disaster_type: DisasterType | str = DisasterType.FLOOD,
    ) -> PipelineResult:
        """Execute the end-to-end analytical pipeline on provided observations and baselines.

        Execution Order (Phase 8 extended):
        1. Validate inputs (site_id, window bounds, previous_state).
        2. Evaluate observation technical quality via QualityEvaluator.
        3. Match baselines by (site_id, parameter) and detect anomalies via AnomalyDetector.
        4. Synthesize temporal features and multi-sensor EvidenceSnapshot via EvidenceAggregator.
        5. Evaluate hazard state (S0-S5) and validate transitions via StateEngine.
        6. Calculate synthetic prototype RAI score and confidence via RAICalculator.
        7. Estimate synthetic prototype Action Window duration via AWEEstimator.
        8. Construct explainable, traceable DecisionExplanation via DecisionExplanationBuilder.
        9. Generate alert event via AlertService (Phase 8).
        10. Generate learning proposals for eligible parameters via LearningService (Phase 8).
        11. Assemble ProcessingSummary and aggregate into final immutable PipelineResult.

        Args:
            observations: List of Canonical Observation instances.
            baselines: List of historical BaselineProfile instances.
            site_id: Target monitoring site code.
            start_time: Window start timestamp (inclusive, UTC).
            end_time: Window end timestamp (inclusive, UTC).
            previous_state: Optional prior hazard state level (S0-S5) for transition validation.

        Returns:
            PipelineResult containing outputs from all pipeline stages and execution status.
        """
        # Normalize disaster_type
        if isinstance(disaster_type, str):
            try:
                norm_disaster = DisasterType(disaster_type.upper().strip())
            except ValueError:
                norm_disaster = DisasterType.FLOOD
        elif isinstance(disaster_type, DisasterType):
            norm_disaster = disaster_type
        else:
            norm_disaster = DisasterType.FLOOD

        disaster_profile = get_disaster_profile(norm_disaster)
        supported_params = disaster_profile.supported_parameters

        # Start execution run trace (Phase 9)
        run_id = self.tracer.start_run(
            site_id=site_id if isinstance(site_id, str) and site_id else "UNKNOWN",
            disaster_type=norm_disaster.value,
        )
        pipeline_id = run_id
        now = datetime.now(timezone.utc)
        errors: list[str] = []

        # 1. Input validation stage (INPUT)
        evt_input = self.tracer.start_stage(
            run_id=run_id,
            stage=PipelineStage.INPUT,
            input_count=len(observations) if isinstance(observations, list) else None,
            message="Validating pipeline input parameters",
        )

        if not site_id or not isinstance(site_id, str):
            err = "site_id must be a non-empty string."
            self.tracer.fail_stage(run_id=run_id, event_id=evt_input, error_type="ValueError", error_message=err)
            trace = self.tracer.finish_run(run_id=run_id, status=AuditStatus.FAILED)
            return PipelineResult(
                pipeline_id=pipeline_id,
                run_id=run_id,
                trace=trace,
                site_id=site_id or "UNKNOWN",
                disaster_type=norm_disaster,
                timestamp=end_time,
                status=PipelineStatus.FAILED,
                observation_count=len(observations) if isinstance(observations, list) else 0,
                valid_observation_count=0,
                errors=[err],
                completed_at=now,
            )

        if start_time > end_time:
            err = "start_time must be less than or equal to end_time."
            self.tracer.fail_stage(run_id=run_id, event_id=evt_input, error_type="ValueError", error_message=err)
            trace = self.tracer.finish_run(run_id=run_id, status=AuditStatus.FAILED)
            return PipelineResult(
                pipeline_id=pipeline_id,
                run_id=run_id,
                trace=trace,
                site_id=site_id,
                disaster_type=norm_disaster,
                timestamp=end_time,
                status=PipelineStatus.FAILED,
                observation_count=len(observations),
                valid_observation_count=0,
                errors=[err],
                completed_at=now,
            )

        parsed_previous_state: StateLevel | None = None
        if previous_state is not None:
            if isinstance(previous_state, StateLevel):
                parsed_previous_state = previous_state
            elif isinstance(previous_state, str):
                try:
                    parsed_previous_state = StateLevel(previous_state)
                except ValueError:
                    err = (
                        f"Invalid previous_state '{previous_state}'. "
                        f"Must be one of {[s.value for s in StateLevel]}."
                    )
                    self.tracer.fail_stage(run_id=run_id, event_id=evt_input, error_type="ValueError", error_message=err)
                    trace = self.tracer.finish_run(run_id=run_id, status=AuditStatus.FAILED)
                    return PipelineResult(
                        pipeline_id=pipeline_id,
                        run_id=run_id,
                        trace=trace,
                        site_id=site_id,
                        timestamp=end_time,
                        status=PipelineStatus.FAILED,
                        observation_count=len(observations),
                        valid_observation_count=0,
                        errors=[err],
                        completed_at=now,
                    )
            else:
                err = "previous_state must be a StateLevel, str, or None."
                self.tracer.fail_stage(run_id=run_id, event_id=evt_input, error_type="TypeError", error_message=err)
                trace = self.tracer.finish_run(run_id=run_id, status=AuditStatus.FAILED)
                return PipelineResult(
                    pipeline_id=pipeline_id,
                    run_id=run_id,
                    trace=trace,
                    site_id=site_id,
                    timestamp=end_time,
                    status=PipelineStatus.FAILED,
                    observation_count=len(observations),
                    valid_observation_count=0,
                    errors=[err],
                    completed_at=now,
                )

        self.tracer.complete_stage(
            run_id=run_id,
            event_id=evt_input,
            output_count=len(observations),
            message="Input parameters successfully validated",
        )

        # 2. Evaluate observation quality — ALL observations, preserving results (QUALITY)
        observation_count = len(observations)
        evt_quality = self.tracer.start_stage(
            run_id=run_id,
            stage=PipelineStage.QUALITY,
            input_count=observation_count,
            message="Evaluating observation technical quality",
        )
        quality_assessments: list[QualityAssessment] = []
        valid_observations: list[Observation] = []
        for obs in observations:
            qa = self.quality_evaluator.evaluate(obs)
            quality_assessments.append(qa)
            if qa.status == QualityStatus.VALID:
                valid_observations.append(obs)

        valid_observation_count = len(valid_observations)
        self.tracer.complete_stage(
            run_id=run_id,
            event_id=evt_quality,
            output_count=valid_observation_count,
            message=f"Quality evaluation complete: {valid_observation_count}/{observation_count} valid",
        )

        # 3. Baseline matching/profiling stage (BASELINE)
        # Note: Baseline profiles are matched during anomaly detection rather than computed here
        evt_baseline = self.tracer.start_stage(
            run_id=run_id,
            stage=PipelineStage.BASELINE,
            input_count=len(baselines),
            message="Matching historical baseline profiles",
        )
        self.tracer.skip_stage(
            run_id=run_id,
            event_id=evt_baseline,
            message="Baseline computation is not directly executed in orchestration; matched during anomaly detection.",
        )

        if len(baselines) == 0:
            errors.append("No baseline profiles provided; anomaly detection evaluated as INSUFFICIENT_BASELINE.")

        # 4. Anomaly detection across observations against matched baselines (ANOMALY)
        evt_anomaly = self.tracer.start_stage(
            run_id=run_id,
            stage=PipelineStage.ANOMALY,
            input_count=observation_count,
            message="Evaluating statistical deviations against baselines",
        )
        anomaly_assessments = self.anomaly_detector.detect_batch(
            observations=observations,
            baselines=baselines,
        )
        self.tracer.complete_stage(
            run_id=run_id,
            event_id=evt_anomaly,
            output_count=len(anomaly_assessments),
            message=f"Anomaly evaluation completed with {len(anomaly_assessments)} assessments",
        )

        # 5. Temporal feature generation (FEATURES)
        evt_features = self.tracer.start_stage(
            run_id=run_id,
            stage=PipelineStage.FEATURES,
            input_count=observation_count,
            message="Synthesizing temporal rate-of-change and directional features",
        )
        param_features = {}
        for p in supported_params:
            feat = self.temporal_feature_builder.build(
                observations=observations,
                anomaly_assessments=anomaly_assessments,
                site_id=site_id,
                parameter=p,
                start_time=start_time,
                end_time=end_time,
            )
            param_features[p] = feat

        self.tracer.complete_stage(
            run_id=run_id,
            event_id=evt_features,
            output_count=len(param_features),
            message="Temporal features synthesized",
        )

        # 6. Multi-sensor evidence aggregation (EVIDENCE)
        evt_evidence = self.tracer.start_stage(
            run_id=run_id,
            stage=PipelineStage.EVIDENCE,
            input_count=len(anomaly_assessments),
            message="Aggregating multi-sensor evidence snapshot",
        )
        disaster_evidence = build_disaster_evidence(
            disaster_type=norm_disaster,
            site_id=site_id,
            timestamp=end_time,
            features_by_param=param_features,
        )

        if norm_disaster == DisasterType.FLOOD:
            evidence_snapshot = self.evidence_aggregator.aggregate(
                observations=observations,
                anomaly_assessments=anomaly_assessments,
                site_id=site_id,
                timestamp=end_time,
                start_time=start_time,
            )
        else:
            evidence_snapshot = EvidenceSnapshot(
                site_id=site_id,
                timestamp=end_time,
                rainfall_feature=param_features.get(ParameterType.RAINFALL),
                water_level_feature=param_features.get(ParameterType.WATER_LEVEL),
                soil_moisture_feature=param_features.get(ParameterType.SOIL_MOISTURE),
                available_parameters=[p for p in (ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE) if p in disaster_evidence.available_parameters],
                missing_parameters=[p for p in (ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE) if p in disaster_evidence.missing_parameters],
                coverage_ratio=disaster_evidence.coverage_ratio,
                anomaly_count=disaster_evidence.anomaly_count,
                anomalous_parameters=[p for p in (ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE) if p in disaster_evidence.anomalous_parameters],
            )

        self.tracer.complete_stage(
            run_id=run_id,
            event_id=evt_evidence,
            output_count=len(disaster_evidence.available_parameters),
            message=f"Multi-sensor evidence aggregated with coverage {disaster_evidence.coverage_ratio:.2f}",
        )

        # 7. State classification and transition validation (STATE)
        evt_state = self.tracer.start_stage(
            run_id=run_id,
            stage=PipelineStage.STATE,
            input_count=len(disaster_evidence.available_parameters),
            message="Evaluating hazard state and transition validity",
        )
        try:
            if norm_disaster == DisasterType.FLOOD:
                state_assessment = self.state_engine.evaluate(
                    evidence_snapshot=evidence_snapshot,
                    anomaly_assessments=anomaly_assessments,
                    previous_state=parsed_previous_state,
                )
                disaster_state = DisasterStateAssessment(
                    disaster_type=norm_disaster,
                    site_id=site_id,
                    timestamp=end_time,
                    previous_state=parsed_previous_state,
                    current_state=state_assessment.state,
                    state_changed=state_assessment.state_changed,
                    evidence_coverage=state_assessment.evidence_coverage,
                    anomaly_count=state_assessment.anomaly_count,
                    anomalous_parameters=state_assessment.anomalous_parameters,
                    rising_parameters=disaster_evidence.rising_parameters,
                    primary_rationale=state_assessment.supporting_reasons[0] if state_assessment.supporting_reasons else "Normal baseline",
                )
            else:
                target_state, rationale = evaluate_disaster_state(norm_disaster, disaster_evidence)
                if parsed_previous_state is not None:
                    p_lvl = int(parsed_previous_state.value[1])
                    t_lvl = int(target_state.value[1])
                    if t_lvl > p_lvl + 1:
                        next_lvl = p_lvl + 1
                    elif t_lvl < p_lvl - 1:
                        next_lvl = p_lvl - 1
                    else:
                        next_lvl = t_lvl
                    curr_state = StateLevel(f"S{next_lvl}")
                    state_changed = (curr_state != parsed_previous_state)
                else:
                    curr_state = target_state
                    state_changed = True

                disaster_state = DisasterStateAssessment(
                    disaster_type=norm_disaster,
                    site_id=site_id,
                    timestamp=end_time,
                    previous_state=parsed_previous_state,
                    current_state=curr_state,
                    state_changed=state_changed,
                    evidence_coverage=disaster_evidence.coverage_ratio,
                    anomaly_count=disaster_evidence.anomaly_count,
                    anomalous_parameters=disaster_evidence.anomalous_parameters,
                    rising_parameters=disaster_evidence.rising_parameters,
                    primary_rationale=rationale,
                )
                state_assessment = StateAssessment(
                    site_id=site_id,
                    timestamp=end_time,
                    state=curr_state,
                    previous_state=parsed_previous_state,
                    state_changed=state_changed,
                    evidence_coverage=disaster_evidence.coverage_ratio,
                    anomaly_count=disaster_evidence.anomaly_count,
                    anomalous_parameters=disaster_evidence.anomalous_parameters,
                    supporting_reasons=[rationale],
                )

            self.tracer.complete_stage(
                run_id=run_id,
                event_id=evt_state,
                output_count=1,
                message=f"Hazard state classified as {state_assessment.state.value}",
            )
        except StateTransitionError as ste:
            err = f"State transition validation failed: {ste}"
            errors.append(err)
            completed = datetime.now(timezone.utc)
            self.tracer.fail_stage(
                run_id=run_id,
                event_id=evt_state,
                error_type="StateTransitionError",
                error_message=str(ste),
            )
            trace = self.tracer.finish_run(run_id=run_id, status=AuditStatus.FAILED)
            return PipelineResult(
                pipeline_id=pipeline_id,
                run_id=run_id,
                trace=trace,
                site_id=site_id,
                disaster_type=norm_disaster,
                timestamp=end_time,
                status=PipelineStatus.FAILED,
                observation_count=observation_count,
                valid_observation_count=valid_observation_count,
                quality_assessments=quality_assessments,
                anomaly_assessments=anomaly_assessments,
                evidence_snapshot=evidence_snapshot,
                state_assessment=None,
                rai_assessment=None,
                awe_assessment=None,
                explanation=None,
                alert_event=None,
                learning_proposals=[],
                errors=errors,
                completed_at=completed,
                processing_summary=ProcessingSummary(
                    pipeline_id=pipeline_id,
                    site_id=site_id,
                    disaster_type=norm_disaster.value,
                    status=PipelineStatus.FAILED,
                    observation_count=observation_count,
                    valid_observation_count=valid_observation_count,
                    state_level=None,
                    alert_severity=None,
                    learning_proposal_count=0,
                    error_count=len(errors),
                ),
            )
        except Exception as exc:
            err = f"State evaluation encountered an error: {exc}"
            errors.append(err)
            completed = datetime.now(timezone.utc)
            self.tracer.fail_stage(
                run_id=run_id,
                event_id=evt_state,
                error_type=type(exc).__name__,
                error_message=str(exc),
            )
            trace = self.tracer.finish_run(run_id=run_id, status=AuditStatus.FAILED)
            return PipelineResult(
                pipeline_id=pipeline_id,
                run_id=run_id,
                trace=trace,
                site_id=site_id,
                disaster_type=norm_disaster,
                timestamp=end_time,
                status=PipelineStatus.FAILED,
                observation_count=observation_count,
                valid_observation_count=valid_observation_count,
                quality_assessments=quality_assessments,
                anomaly_assessments=anomaly_assessments,
                evidence_snapshot=evidence_snapshot,
                state_assessment=None,
                rai_assessment=None,
                awe_assessment=None,
                explanation=None,
                alert_event=None,
                learning_proposals=[],
                errors=errors,
                completed_at=completed,
                processing_summary=ProcessingSummary(
                    pipeline_id=pipeline_id,
                    site_id=site_id,
                    disaster_type=norm_disaster.value,
                    status=PipelineStatus.FAILED,
                    observation_count=observation_count,
                    valid_observation_count=valid_observation_count,
                    state_level=None,
                    alert_severity=None,
                    learning_proposal_count=0,
                    error_count=len(errors),
                ),
            )

        # 8. RAI calculation (RAI)
        evt_rai = self.tracer.start_stage(
            run_id=run_id,
            stage=PipelineStage.RAI,
            input_count=1,
            message="Calculating synthetic prototype RAI score",
        )
        rai_assessment = self.rai_engine.calculate(
            state_assessment=state_assessment,
            evidence=evidence_snapshot,
        )
        self.tracer.complete_stage(
            run_id=run_id,
            event_id=evt_rai,
            output_count=1,
            message=f"RAI score calculated: {rai_assessment.rai_score:.2f}",
        )

        # 9. AWE estimation (AWE)
        evt_awe = self.tracer.start_stage(
            run_id=run_id,
            stage=PipelineStage.AWE,
            input_count=1,
            message="Estimating synthetic prototype Action Window duration",
        )
        awe_assessment = self.awe_engine.estimate(
            state_assessment=state_assessment,
            evidence=evidence_snapshot,
            rai=rai_assessment,
        )
        self.tracer.complete_stage(
            run_id=run_id,
            event_id=evt_awe,
            output_count=1,
            message=f"AWE window estimated: {awe_assessment.estimated_window_minutes} min",
        )

        # 10. Decision explanation and traceability (EXPLANATION)
        obs_ids = [obs.observation_id for obs in observations if obs.site_id == site_id]
        evt_exp = self.tracer.start_stage(
            run_id=run_id,
            stage=PipelineStage.EXPLANATION,
            input_count=len(obs_ids),
            message="Constructing structured decision explanation",
        )
        explanation = self.explanation_builder.build(
            state_assessment=state_assessment,
            evidence_snapshot=evidence_snapshot,
            rai_assessment=rai_assessment,
            awe_assessment=awe_assessment,
            observation_ids=obs_ids,
            disaster_type=norm_disaster.value,
        )
        self.tracer.complete_stage(
            run_id=run_id,
            event_id=evt_exp,
            output_count=1,
            message="Decision explanation constructed",
        )

        # 11. Alert engine (Phase 8) — use existing AlertService (ALERT)
        evt_alert = self.tracer.start_stage(
            run_id=run_id,
            stage=PipelineStage.ALERT,
            input_count=1,
            message="Evaluating operational alert generation",
        )
        alert_event: AlertEvent | None = None
        try:
            alert_event = self.alert_service.create_alert(
                state_assessment=state_assessment,
                evidence_snapshot=evidence_snapshot,
                explanation=explanation,
                rai_assessment=rai_assessment,
                awe_assessment=awe_assessment,
            )
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Alert generation encountered a non-fatal error: {exc}")

        self.tracer.complete_stage(
            run_id=run_id,
            event_id=evt_alert,
            output_count=1 if alert_event else 0,
            message=f"Alert evaluation complete (severity: {alert_event.severity.value if alert_event else 'None'})",
        )

        # 12. Learning proposals (Phase 8) (LEARNING)
        evt_learning = self.tracer.start_stage(
            run_id=run_id,
            stage=PipelineStage.LEARNING,
            input_count=len(supported_params),
            message="Evaluating baseline update learning proposals",
        )
        learning_proposals: list[BaselineUpdateProposal] = []
        for param in supported_params:
            matching_baseline = next(
                (
                    b for b in baselines
                    if b.site_id == site_id
                    and b.parameter == param
                    and getattr(b, "disaster_type", norm_disaster.value) == norm_disaster.value
                ),
                None,
            )
            if matching_baseline is None:
                continue
            try:
                proposal = self.learning_service.propose_update(
                    existing_baseline=matching_baseline,
                    observations=observations,
                    anomaly_assessments=anomaly_assessments,
                    site_id=site_id,
                    parameter=param,
                )
                if getattr(proposal, "disaster_type", None) != norm_disaster.value:
                    p_dump = proposal.model_dump()
                    p_dump["disaster_type"] = norm_disaster.value
                    proposal = BaselineUpdateProposal(**p_dump)
                learning_proposals.append(proposal)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Learning proposal for {param.value} encountered a non-fatal error: {exc}")

        self.tracer.complete_stage(
            run_id=run_id,
            event_id=evt_learning,
            output_count=len(learning_proposals),
            message=f"Generated {len(learning_proposals)} baseline update proposals",
        )

        # 13. Output compilation stage (OUTPUT)
        evt_output = self.tracer.start_stage(
            run_id=run_id,
            stage=PipelineStage.OUTPUT,
            input_count=1,
            message="Assembling final summary and result",
        )
        if observation_count == 0 or valid_observation_count == 0:
            status = PipelineStatus.INSUFFICIENT_DATA
        elif (
            valid_observation_count < observation_count
            or evidence_snapshot.coverage_ratio < 1.0
            or len(baselines) == 0
            or any(
                a.status in (AnomalyStatus.INSUFFICIENT_BASELINE, AnomalyStatus.INSUFFICIENT_QUALITY)
                for a in anomaly_assessments
            )
        ):
            status = PipelineStatus.PARTIAL
        else:
            status = PipelineStatus.COMPLETE

        completed_at = datetime.now(timezone.utc)

        summary = ProcessingSummary(
            pipeline_id=pipeline_id,
            site_id=site_id,
            disaster_type=norm_disaster.value,
            status=status,
            observation_count=observation_count,
            valid_observation_count=valid_observation_count,
            state_level=state_assessment.state.value if state_assessment else None,
            alert_severity=alert_event.severity.value if alert_event else None,
            learning_proposal_count=len(learning_proposals),
            error_count=len(errors),
        )

        self.tracer.complete_stage(
            run_id=run_id,
            event_id=evt_output,
            output_count=1,
            message="Pipeline processing complete",
        )

        trace = self.tracer.finish_run(run_id=run_id, status=AuditStatus.COMPLETED)

        return PipelineResult(
            pipeline_id=pipeline_id,
            run_id=run_id,
            trace=trace,
            site_id=site_id,
            disaster_type=norm_disaster,
            timestamp=end_time,
            status=status,
            observation_count=observation_count,
            valid_observation_count=valid_observation_count,
            quality_assessments=quality_assessments,
            anomaly_assessments=anomaly_assessments,
            evidence_snapshot=evidence_snapshot,
            disaster_evidence=disaster_evidence,
            state_assessment=state_assessment,
            disaster_state=disaster_state,
            rai_assessment=rai_assessment,
            awe_assessment=awe_assessment,
            explanation=explanation,
            alert_event=alert_event,
            learning_proposals=learning_proposals,
            processing_summary=summary,
            errors=errors,
            completed_at=completed_at,
        )

    def run_input(self, pipeline_input: PipelineInput) -> PipelineResult:
        """Convenience execution method taking a validated PipelineInput bundle."""
        return self.run(
            observations=pipeline_input.observations,
            baselines=pipeline_input.baselines,
            site_id=pipeline_input.site_id,
            start_time=pipeline_input.start_time,
            end_time=pipeline_input.end_time,
            previous_state=pipeline_input.previous_state,
            disaster_type=pipeline_input.disaster_type,
        )

    def process(
        self,
        observations: list[Observation],
        baselines: list[BaselineProfile],
        site_id: str,
        start_time: datetime,
        end_time: datetime,
        previous_state: StateLevel | str | None = None,
    ) -> PipelineResult:
        """Alias for run() following existing project architecture conventions."""
        return self.run(
            observations=observations,
            baselines=baselines,
            site_id=site_id,
            start_time=start_time,
            end_time=end_time,
            previous_state=previous_state,
        )

    def process_batch(
        self,
        batch: list[dict],
    ) -> list[PipelineResult]:
        """Process multiple pipeline inputs as a batch.

        Args:
            batch: List of dicts each containing 'observations', 'baselines',
                   'site_id', 'start_time', 'end_time', and optional 'previous_state'.

        Returns:
            List of PipelineResult instances, one per batch item.
        """
        results: list[PipelineResult] = []
        for item in batch:
            result = self.run(
                observations=item.get("observations", []),
                baselines=item.get("baselines", []),
                site_id=item.get("site_id", ""),
                start_time=item["start_time"],
                end_time=item["end_time"],
                previous_state=item.get("previous_state"),
            )
            results.append(result)
        return results
