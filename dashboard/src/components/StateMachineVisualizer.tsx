import React from 'react';
import type { StateAssessment, StateLevel } from '../api/types';

interface StateMachineVisualizerProps {
  assessment: StateAssessment | null;
}

interface StateNode {
  level: StateLevel;
  title: string;
  subtitle: string;
  colorVar: string;
}

export const StateMachineVisualizer: React.FC<StateMachineVisualizerProps> = ({ assessment }) => {
  const states: StateNode[] = [
    { level: 'S0', title: 'Normal', subtitle: 'Baseline stability', colorVar: 'var(--state-s0)' },
    { level: 'S1', title: 'Advisory', subtitle: 'Initial variance', colorVar: 'var(--state-s1)' },
    { level: 'S2', title: 'Alert', subtitle: 'Statistical anomaly', colorVar: 'var(--state-s2)' },
    { level: 'S3', title: 'Pre-Action', subtitle: 'Multi-sensor convergence', colorVar: 'var(--state-s3)' },
    { level: 'S4', title: 'Action', subtitle: 'Action window open', colorVar: 'var(--state-s4)' },
    { level: 'S5', title: 'Emergency', subtitle: 'Peak critical threshold', colorVar: 'var(--state-s5)' },
  ];

  const currentState = assessment?.state || assessment?.current_state || 'S0';
  const prevState = assessment?.previous_state;

  const currentIdx = states.findIndex((s) => s.level === currentState);
  const prevIdx = prevState ? states.findIndex((s) => s.level === prevState) : -1;
  const isRecovery = prevIdx !== -1 && currentIdx < prevIdx;

  return (
    <div className="card state-machine-card">
      <div className="card-header">
        <div>
          <h3 className="card-title">Synthetic State Machine ($S0 \to S5$)</h3>
          <p className="card-subtitle">
            Deterministic state progression based on multi-sensor evidence, anomalies, and temporal trends
          </p>
        </div>
        <div className="state-status-badges">
          {isRecovery && (
            <span className="badge badge-info">Controlled Recovery Sequence</span>
          )}
          <span className="badge badge-success">
            {assessment?.state_changed ? 'State Transitioned' : 'State Steady'}
          </span>
        </div>
      </div>

      {/* State Flow Nodes */}
      <div className="state-nodes-container">
        {states.map((st, index) => {
          const isCurrent = st.level === currentState;
          const isPast = prevIdx !== -1 && st.level === prevState;
          const isTraversed = index <= currentIdx;

          return (
            <div key={st.level} className="state-node-wrapper">
              <div
                className={`state-node ${isCurrent ? 'node-active' : ''} ${isPast ? 'node-past' : ''} ${isTraversed ? 'node-traversed' : ''}`}
                style={{ '--node-color': st.colorVar } as React.CSSProperties}
              >
                <div className="state-node-badge">{st.level}</div>
                <div className="state-node-title">{st.title}</div>
                <div className="state-node-desc">{st.subtitle}</div>
                {isCurrent && (
                  <div className="current-indicator-pill">
                    <span className="pulse-dot"></span>
                    ACTIVE
                  </div>
                )}
                {isPast && !isCurrent && (
                  <div className="past-indicator-pill">PREVIOUS</div>
                )}
              </div>

              {index < states.length - 1 && (
                <div className={`state-connector ${index < currentIdx ? 'connector-active' : ''}`}>
                  <span className="connector-arrow">→</span>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Transition Diagnostics */}
      <div className="state-transition-footer">
        <div className="transition-meta-item">
          <span className="meta-label">Transition:</span>
          <span className="meta-value font-mono">
            {prevState ? `${prevState} → ${currentState}` : `Initial (${currentState})`}
          </span>
        </div>

        <div className="transition-meta-item">
          <span className="meta-label">Evidence Coverage:</span>
          <span className="meta-value font-mono">
            {assessment?.evidence_coverage !== undefined ? `${(assessment.evidence_coverage * 100).toFixed(0)}%` : '100%'}
          </span>
        </div>

        <div className="transition-meta-item">
          <span className="meta-label">Assessment Rule / Rationale:</span>
          <span className="meta-value">
            {assessment?.supporting_reasons?.join('; ') || 'Nominal operational state maintained within baseline envelopes.'}
          </span>
        </div>
      </div>
    </div>
  );
};
