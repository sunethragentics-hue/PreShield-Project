/**
 * TypeScript definitions matching PRE-SHIELD Backend Data Contracts.
 * Exact alignment with Phase 1–10 Pydantic and SQLAlchemy models.
 */

export type ParameterType =
  | 'rainfall'
  | 'water_level'
  | 'soil_moisture'
  | 'ground_tilt'
  | 'ground_displacement'
  | 'ground_acceleration'
  | 'seismic_vibration';

export type DisasterType = 'FLOOD' | 'LANDSLIDE' | 'EARTHQUAKE';

export type StateLevel = 'S0' | 'S1' | 'S2' | 'S3' | 'S4' | 'S5';

export type TrendDirection = 'RISING' | 'FALLING' | 'STABLE' | 'INSUFFICIENT_DATA';

export type QualityStatus = 'VALID' | 'DEGRADED' | 'INVALID';

export type AnomalyStatus = 'ANOMALOUS' | 'NORMAL' | 'INSUFFICIENT_DATA';

export type AlertSeverity = 'INFO' | 'WARNING' | 'CRITICAL';

export type NotificationChannel = 'CONSOLE' | 'EMAIL' | 'SMS';

export type PipelineStatus = 'COMPLETE' | 'SUCCESS' | 'PARTIAL' | 'INSUFFICIENT_DATA' | 'FAILED';

export type ScenarioType =
  | 'NORMAL'
  | 'ESCALATING'
  | 'RECOVERING'
  | 'SENSOR_DEGRADED'
  | 'SENSOR_MISSING';

export interface Observation {
  id?: number | string;
  observation_id: string;
  timestamp: string;
  received_at: string;
  site_id: string;
  source_id: string;
  sensor_id?: string | null;
  parameter: ParameterType;
  value: number;
  unit: string;
  quality_score: number;
  reliability_score: number;
  latitude?: number | null;
  longitude?: number | null;
  metadata?: Record<string, unknown>;
}

export interface QualityAssessment {
  observation_id: string;
  status: QualityStatus;
  quality_score: number;
  flags: string[];
  evaluated_at: string;
}

export interface AnomalyAssessment {
  observation_id: string;
  site_id: string;
  parameter: string;
  value: number;
  baseline_mean: number;
  baseline_std: number;
  z_score: number;
  is_anomaly: boolean;
  anomaly_status: AnomalyStatus;
  evaluated_at: string;
}

export interface TemporalFeature {
  site_id: string;
  parameter: string;
  trend_direction: TrendDirection;
  rate_of_change: number | null;
  first_value: number;
  latest_value: number;
  absolute_change: number;
  sample_count: number;
  anomaly_count: number;
  anomaly_ratio: number;
  evaluated_at: string;
}

export interface EvidenceSnapshot {
  site_id: string;
  timestamp: string;
  rainfall_feature: TemporalFeature | null;
  water_level_feature: TemporalFeature | null;
  soil_moisture_feature: TemporalFeature | null;
  available_parameters: ParameterType[];
  missing_parameters: ParameterType[];
  coverage_ratio: number;
  anomaly_count: number;
  anomalous_parameters: ParameterType[];
  conflicting_evidence: boolean;
  conflict_reasons: string[];
  evaluated_at: string;
}

export interface StateAssessment {
  site_id: string;
  timestamp: string;
  state: StateLevel;
  previous_state: StateLevel | null;
  state_changed: boolean;
  evidence_coverage: number;
  anomaly_count: number;
  anomalous_parameters: ParameterType[];
  supporting_reasons: string[];
  evaluated_at: string;
  // UI helpers
  current_state?: StateLevel;
  is_valid_transition?: boolean;
}

export interface RAIAssessment {
  assessment_id: string;
  site_id: string;
  state: StateLevel;
  evidence_coverage: number;
  anomaly_ratio: number;
  rising_parameter_count: number;
  anomalous_parameter_count: number;
  rai_score: number;
  confidence: number;
  computed_at: string;
  reasons: string[];
}

export interface AWEAssessment {
  assessment_id: string;
  site_id: string;
  state: StateLevel;
  rai_score: number;
  estimated_window_minutes: number | null;
  confidence: number;
  status: string;
  computed_at: string;
  reasons: string[];
  // UI helper
  compressed_window_minutes?: number | null;
}

export interface ExplanationFactor {
  factor: string;
  value: string;
  description: string;
}

export interface EvidenceTrace {
  observation_ids: string[];
  parameters: ParameterType[];
  anomaly_count: number;
  coverage_ratio: number;
}

export interface DecisionExplanation {
  explanation_id: string;
  site_id: string;
  timestamp: string;
  state: StateLevel;
  previous_state: StateLevel | null;
  state_changed: boolean;
  evidence_coverage: number;
  anomaly_count: number;
  anomalous_parameters: ParameterType[];
  rising_parameters: ParameterType[];
  falling_parameters: ParameterType[];
  stable_parameters: ParameterType[];
  rai_score: number | null;
  rai_confidence: number | null;
  awe_status: string | null;
  awe_estimated_minutes: number | null;
  primary_rationale: string;
  factors: ExplanationFactor[];
  trace: EvidenceTrace;
  created_at: string;
}

export interface AlertEvent {
  alert_id: string;
  site_id: string;
  timestamp: string;
  state: StateLevel;
  severity: AlertSeverity;
  status: string;
  title: string;
  message: string;
  primary_rationale: string;
  evidence_coverage: number;
  anomaly_count: number;
  anomalous_parameters: ParameterType[];
  rising_parameters: ParameterType[];
  rai_score: number | null;
  rai_confidence: number | null;
  awe_status: string | null;
  awe_estimated_minutes: number | null;
  explanation_id?: string | null;
  created_at: string;
  notification_channels: NotificationChannel[];
  // UI helper
  suppressed?: boolean;
}

export interface BaselineStatistics {
  count: number;
  mean: number;
  std: number;
  min_value: number;
  max_value: number;
}

export interface BaselineUpdateProposal {
  proposal_id: string;
  site_id: string;
  parameter: ParameterType;
  existing_statistics?: BaselineStatistics;
  proposed_statistics?: BaselineStatistics;
  existing_mean?: number;
  existing_std?: number;
  proposed_mean?: number;
  proposed_std?: number;
  sample_count?: number;
  delta_mean_percent?: number;
  approved?: boolean;
  status?: string;
  created_at: string;
}

export interface AuditEvent {
  event_id: string;
  run_id: string;
  stage: string;
  status: string;
  started_at: string;
  completed_at: string | null;
  duration_ms: number | null;
  message: string | null;
  input_count: number | null;
  output_count: number | null;
  error_type: string | null;
  error_message: string | null;
  metadata: Record<string, string>;
  created_at: string;
}

export interface PipelineRunTrace {
  run_id: string;
  site_id: string;
  started_at: string;
  completed_at: string | null;
  status: string;
  stage_events: AuditEvent[];
  completed_stage_count: number;
  failed_stage_count: number;
  skipped_stage_count: number;
  total_stage_count: number;
  duration_ms: number | null;
  error_count: number;
  created_at: string;
}

export interface ProcessingSummary {
  pipeline_id: string;
  site_id: string;
  status: PipelineStatus;
  observation_count: number;
  valid_observation_count: number;
  state_level: string | null;
  alert_severity: string | null;
  learning_proposal_count: number;
  error_count: number;
}

export interface DisasterProfile {
  disaster_type: DisasterType;
  supported_parameters: ParameterType[];
  description: string;
}

export interface PipelineResult {
  pipeline_id: string;
  site_id: string;
  disaster_type?: DisasterType | null;
  timestamp: string;
  status: PipelineStatus;
  observation_count: number;
  valid_observation_count: number;
  quality_assessments: QualityAssessment[];
  anomaly_assessments: AnomalyAssessment[];
  evidence_snapshot: EvidenceSnapshot | null;
  state_assessment: StateAssessment | null;
  rai_assessment: RAIAssessment | null;
  awe_assessment: AWEAssessment | null;
  explanation: DecisionExplanation | null;
  alert_event: AlertEvent | null;
  learning_proposals: BaselineUpdateProposal[];
  processing_summary?: ProcessingSummary | null;
  errors: string[];
  completed_at: string;
  run_id?: string | null;
  trace?: PipelineRunTrace | null;
}

export interface ReplayResult {
  replay_id: string;
  scenario_type: ScenarioType;
  site_id: string;
  total_steps: number;
  successful_steps: number;
  failed_steps: number;
  states_observed: string[];
  final_state: string | null;
  run_ids: string[];
  trace_ids: string[];
  alerts_triggered: number;
  alerts_generated: number;
  learning_proposals_generated: number;
  duration_ms: number;
  overall_status: string;
  validation_passed: boolean;
  validation_errors: string[];
  created_at: string;
}

export interface ScenarioInfo {
  scenario_type: ScenarioType;
  name: string;
  description: string;
  step_count: number;
  expected_trajectory: string[];
}

export interface PipelineEvaluateRequest {
  site_id: string;
  disaster_type?: DisasterType;
  observations: Observation[];
  baselines?: unknown[];
  start_time: string;
  end_time: string;
  previous_state?: StateLevel | null;
}

