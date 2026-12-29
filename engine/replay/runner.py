"""Scenario replay runner for PRE-SHIELD validation and demonstration.

Phase 10: Prototype Validation, Scenario Replay & End-to-End Demonstration Layer.
Coordinates the execution of deterministic synthetic scenarios through the
full PRE-SHIELD analytical pipeline (Phases 1-9) without database writes,
external network calls, or hardware/MQTT dependencies.

Architectural Rules:
- Software-only execution of existing PREShieldPipeline.
- Never writes to any database or makes external network calls.
- Preserves complete determinism: same input produces identical output.
- Captures run and trace correlation IDs from Phase 9 observability.
"""

from datetime import datetime, timezone
import time
from uuid import NAMESPACE_DNS, UUID, uuid5

from backend.app.models.observation import Observation
from engine.baseline.models import BaselineProfile
from engine.disaster.models import DisasterType
from engine.pipeline.models import PipelineStatus
from engine.pipeline.orchestrator import PREShieldPipeline
from engine.replay.models import ReplayResult, ReplayStep, ScenarioType
from engine.replay.scenarios import ScenarioFactory, create_default_baselines
from engine.replay.validator import ReplayValidator
from engine.state.models import StateLevel

SCENARIO_DISASTER_MAP: dict[ScenarioType, DisasterType] = {
    ScenarioType.NORMAL: DisasterType.FLOOD,
    ScenarioType.ESCALATING: DisasterType.FLOOD,
    ScenarioType.RECOVERING: DisasterType.FLOOD,
    ScenarioType.SENSOR_DEGRADED: DisasterType.FLOOD,
    ScenarioType.SENSOR_MISSING: DisasterType.FLOOD,
    ScenarioType.LS_ESCALATING: DisasterType.LANDSLIDE,
    ScenarioType.LS_RECOVERING: DisasterType.LANDSLIDE,
    ScenarioType.EQ_ESCALATING: DisasterType.EARTHQUAKE,
    ScenarioType.EQ_RECOVERING: DisasterType.EARTHQUAKE,
}


class ScenarioReplayRunner:
    """Coordinates deterministic replay execution through the PRE-SHIELD pipeline."""

    def __init__(
        self,
        pipeline: PREShieldPipeline | None = None,
        baselines: list[BaselineProfile] | None = None,
        validator: ReplayValidator | None = None,
    ) -> None:
        """Initialize the replay runner with optional custom dependencies.

        Args:
            pipeline: Pre-configured PREShieldPipeline instance or None for default.
            baselines: Optional pre-configured baseline profiles. If None, default
                baselines are generated per site.
            validator: Optional ReplayValidator instance.
        """
        self.pipeline = pipeline or PREShieldPipeline()
        self.baselines = baselines
        self.validator = validator or ReplayValidator()
        self.last_pipeline_result = None

    def run(
        self,
        steps: list[ReplayStep],
        scenario_type: ScenarioType,
        site_id: str = "site-01",
    ) -> ReplayResult:
        """Execute a deterministic sequence of replay steps through the pipeline.

        Args:
            steps: Ordered list of ReplayStep instances to evaluate.
            scenario_type: Category of scenario being executed.
            site_id: Monitoring site code evaluated.

        Returns:
            Immutable ReplayResult detailing step execution, observed states,
            alerts, learning proposals, trace correlations, and validation status.
        """
        start_mono = time.monotonic()
        disaster_type = SCENARIO_DISASTER_MAP.get(scenario_type, DisasterType.FLOOD)

        if self.baselines is not None:
            active_baselines = self.baselines
        elif scenario_type in (ScenarioType.LS_ESCALATING, ScenarioType.LS_RECOVERING):
            active_baselines = ScenarioFactory.create_landslide_baselines(site_id)
        elif scenario_type in (ScenarioType.EQ_ESCALATING, ScenarioType.EQ_RECOVERING):
            active_baselines = ScenarioFactory.create_earthquake_baselines(site_id)
        else:
            active_baselines = create_default_baselines(site_id)

        successful_steps = 0
        failed_steps = 0
        states_observed: list[str] = []
        alerts_triggered = 0
        learning_proposals_count = 0
        run_ids: list[str] = []
        trace_ids: list[str] = []
        current_state: StateLevel | None = None
        final_state: str | None = None

        for step in steps:
            # Convert scenario observations if necessary
            canonical_obs: list[Observation] = []
            for obs in step.observations:
                if hasattr(obs, "to_observation"):
                    canonical_obs.append(obs.to_observation())
                else:
                    canonical_obs.append(obs)

            window_end = step.timestamp
            if canonical_obs:
                window_start = min(o.timestamp for o in canonical_obs)
            else:
                window_start = step.timestamp

            try:
                pipeline_result = self.pipeline.run(
                    observations=canonical_obs,
                    baselines=active_baselines,
                    site_id=site_id,
                    start_time=window_start,
                    end_time=window_end,
                    previous_state=current_state,
                    disaster_type=disaster_type,
                )
                self.last_pipeline_result = pipeline_result

                if pipeline_result.run_id:
                    run_ids.append(str(pipeline_result.run_id))
                if pipeline_result.trace and pipeline_result.trace.run_id:
                    trace_ids.append(str(pipeline_result.trace.run_id))
                elif pipeline_result.run_id:
                    trace_ids.append(str(pipeline_result.run_id))

                if pipeline_result.status in (
                    PipelineStatus.COMPLETE,
                    PipelineStatus.SUCCESS,
                    PipelineStatus.PARTIAL,
                ):
                    successful_steps += 1
                else:
                    failed_steps += 1

                if pipeline_result.state_assessment is not None:
                    step_state = pipeline_result.state_assessment.state
                    states_observed.append(step_state.value)
                    current_state = step_state
                    final_state = step_state.value

                if pipeline_result.alert_event is not None:
                    alerts_triggered += 1

                learning_proposals_count += len(pipeline_result.learning_proposals)

            except Exception:
                failed_steps += 1

        duration_ms = (time.monotonic() - start_mono) * 1000.0
        overall_status = "COMPLETED" if failed_steps == 0 else "FAILED"

        # Construct deterministic replay_id
        seed_str = f"replay:{scenario_type.value}:{site_id}:{steps[0].timestamp.isoformat() if steps else 'empty'}"
        replay_id = uuid5(NAMESPACE_DNS, seed_str)

        # Build candidate result for validation
        candidate = ReplayResult(
            replay_id=replay_id,
            scenario_type=scenario_type,
            site_id=site_id,
            total_steps=len(steps),
            successful_steps=successful_steps,
            failed_steps=failed_steps,
            states_observed=states_observed,
            final_state=final_state,
            run_ids=run_ids,
            trace_ids=trace_ids,
            alerts_triggered=alerts_triggered,
            alerts_generated=alerts_triggered,
            learning_proposals_generated=learning_proposals_count,
            duration_ms=round(duration_ms, 2),
            overall_status=overall_status,
            validation_passed=True,
            validation_errors=[],
        )

        # Check trajectory against step expectations if provided
        val_errors = self.validator.get_validation_errors(candidate)
        expected_states = [s.expected_state for s in steps]
        if any(e is not None for e in expected_states):
            trajectory_match = self.validator.validate_state_trajectory(
                observed_states=candidate.states_observed,
                expected_states=expected_states,
            )
            if not trajectory_match:
                val_errors.append(
                    f"State trajectory mismatch. Expected: {[s.value if s else None for s in expected_states]}, "
                    f"Observed: {candidate.states_observed}"
                )

        is_passed = len(val_errors) == 0

        return candidate.model_copy(
            update={
                "validation_passed": is_passed,
                "validation_errors": val_errors,
            }
        )

    def run_scenario(
        self,
        scenario_type: ScenarioType,
        site_id: str = "site-01",
        start_time: datetime | None = None,
    ) -> ReplayResult:
        """Convenience method to generate and execute a synthetic scenario by type.

        Args:
            scenario_type: Synthetic scenario category to execute.
            site_id: Monitoring site code.
            start_time: Optional base timestamp (defaults to 2026-01-01T00:00:00Z).

        Returns:
            ReplayResult representing the completed replay.
        """
        if start_time is None:
            start_time = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
        steps = ScenarioFactory.create_scenario(scenario_type, site_id, start_time)
        return self.run(steps=steps, scenario_type=scenario_type, site_id=site_id)
