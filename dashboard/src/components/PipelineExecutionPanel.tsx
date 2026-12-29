import React from 'react';
import type { PipelineRunTrace } from '../api/types';

interface PipelineExecutionPanelProps {
  trace: PipelineRunTrace | null | undefined;
}

interface PipelineStageDef {
  number: number;
  name: string;
  stageKey: string;
  description: string;
  phase: string;
}

const PIPELINE_STAGES: PipelineStageDef[] = [
  { number: 1, name: 'INPUT_INGESTION', stageKey: 'INPUT', description: 'Canonical telemetry window validation', phase: 'Phase 1' },
  { number: 2, name: 'QUALITY_EVALUATION', stageKey: 'QUALITY', description: 'Range, completeness, and spike evaluation', phase: 'Phase 4A' },
  { number: 3, name: 'BASELINE_MATCHING', stageKey: 'BASELINE', description: 'Match parameters to historical baseline models', phase: 'Phase 2' },
  { number: 4, name: 'ANOMALY_DETECTION', stageKey: 'ANOMALY', description: 'Z-score deviation against Gaussian envelope', phase: 'Phase 4A' },
  { number: 5, name: 'TEMPORAL_FEATURES', stageKey: 'FEATURES', description: 'Rate of change and trend direction classification', phase: 'Phase 4B' },
  { number: 6, name: 'MULTI_SENSOR_EVIDENCE', stageKey: 'EVIDENCE', description: 'Cross-sensor evidence fusion and coverage scoring', phase: 'Phase 4B' },
  { number: 7, name: 'STATE_TRANSITION', stageKey: 'STATE', description: 'S0->S5 synthetic finite state machine progression', phase: 'Phase 4C' },
  { number: 8, name: 'RAI_COMPUTATION', stageKey: 'RAI', description: 'Risk Assessment Index composite score formulation', phase: 'Phase 4D' },
  { number: 9, name: 'AWE_COMPUTATION', stageKey: 'AWE', description: 'Action Window Estimation and lead-time window calculus', phase: 'Phase 5' },
  { number: 10, name: 'DECISION_EXPLANATION', stageKey: 'EXPLANATION', description: 'Explainable factor attribution and causal rationale', phase: 'Phase 4D' },
  { number: 11, name: 'ALERT_ORCHESTRATION', stageKey: 'ALERT', description: 'Synthetic event creation, routing channels, and cooldown check', phase: 'Phase 6' },
  { number: 12, name: 'LEARNING_EVALUATION', stageKey: 'LEARNING', description: 'Continuous baseline proposal evaluation and drift checking', phase: 'Phase 7' },
  { number: 13, name: 'OUTPUT_ASSEMBLY', stageKey: 'OUTPUT', description: 'Assembles immutable pipeline result contract', phase: 'Phase 8' },
];

export const PipelineExecutionPanel: React.FC<PipelineExecutionPanelProps> = ({ trace }) => {
  const stageEvents = trace?.stage_events || [];
  const totalDuration = trace?.duration_ms ?? 0;

  return (
    <div className="card pipeline-panel-card">
      <div className="card-header">
        <div>
          <h3 className="card-title">13-Stage Topological Pipeline Orchestrator (Phase 8)</h3>
          <p className="card-subtitle">
            Synchronous, deterministic analytical sequence with sub-millisecond per-stage timing
          </p>
        </div>
        <div className="pipeline-header-stats">
          <span className="badge badge-success font-mono">
            Status: {trace?.status || 'COMPLETED'}
          </span>
          <span className="badge badge-info font-mono">
            Total Latency: {totalDuration.toFixed(2)} ms
          </span>
        </div>
      </div>

      <div className="stages-flow-grid">
        {PIPELINE_STAGES.map((st) => {
          const executedEvent = stageEvents.find(
            (e) => e.stage === st.stageKey || e.stage === st.name
          );
          const duration = executedEvent?.duration_ms;
          const status = executedEvent?.status || (trace ? 'COMPLETED' : 'PENDING');
          const isSuccess = status === 'COMPLETED';

          return (
            <div key={st.name} className={`stage-step-card ${isSuccess ? 'stage-success' : ''}`}>
              <div className="stage-step-top">
                <div className="stage-step-number">#{st.number}</div>
                <div className="stage-step-badge">
                  <span className={`status-dot ${isSuccess ? 'dot-success' : 'dot-warning'}`}></span>
                  <span className="font-mono text-xs">{duration !== null && duration !== undefined ? `${duration.toFixed(2)}ms` : '<0.1ms'}</span>
                </div>
              </div>

              <div className="stage-step-name font-mono">{st.name}</div>
              <div className="stage-step-desc">{st.description}</div>
              <div className="stage-step-phase font-mono">{st.phase}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
