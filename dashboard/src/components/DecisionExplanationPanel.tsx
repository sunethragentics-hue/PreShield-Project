import React from 'react';
import type { DecisionExplanation, RAIAssessment } from '../api/types';

interface DecisionExplanationPanelProps {
  explanation: DecisionExplanation | null | undefined;
  raiAssessment: RAIAssessment | null | undefined;
}

export const DecisionExplanationPanel: React.FC<DecisionExplanationPanelProps> = ({
  explanation,
  raiAssessment,
}) => {
  if (!explanation) {
    return (
      <div className="card">
        <p className="text-muted">No decision explanation generated for this run.</p>
      </div>
    );
  }

  const factors = explanation.factors || [];

  return (
    <div className="card explanation-panel-card">
      <div className="card-header">
        <div>
          <h3 className="card-title">Decision Explanation &amp; Traceability (Phase 4D)</h3>
          <p className="card-subtitle">
            Deterministic causality audit trail showing why the system reached this hazard state
          </p>
        </div>
        <div className="explanation-badges">
          <span className="badge badge-info font-mono">
            State: {explanation.state}
          </span>
          {explanation.previous_state && (
            <span className="badge badge-secondary font-mono">
              Prev: {explanation.previous_state}
            </span>
          )}
        </div>
      </div>

      {/* Primary Narrative Summary */}
      <div className="explanation-summary-box">
        <div className="summary-icon">💡</div>
        <div className="summary-content">
          <h4 className="summary-heading">Primary Decision Rationale</h4>
          <p className="summary-text">{explanation.primary_rationale || 'System operating in nominal state.'}</p>
        </div>
      </div>

      {/* RAI Composite Metric Breakdown */}
      {raiAssessment && (
        <div className="rai-breakdown-box">
          <div className="rai-breakdown-header">
            <span className="rai-title">Risk Assessment Index (RAI) Composite Score</span>
            <span className="rai-value font-mono">{(raiAssessment.rai_score * 100).toFixed(1)}%</span>
          </div>
          <div className="rai-components-grid">
            <div className="rai-stat">
              <span className="rai-stat-label">Coverage Factor:</span>
              <span className="rai-stat-val font-mono">{(raiAssessment.evidence_coverage * 100).toFixed(0)}%</span>
            </div>
            <div className="rai-stat">
              <span className="rai-stat-label">Anomaly Ratio:</span>
              <span className="rai-stat-val font-mono">{(raiAssessment.anomaly_ratio * 100).toFixed(1)}%</span>
            </div>
            <div className="rai-stat">
              <span className="rai-stat-label">Confidence:</span>
              <span className="rai-stat-val font-mono">{(raiAssessment.confidence * 100).toFixed(0)}%</span>
            </div>
          </div>
        </div>
      )}

      {/* Contributing Factors Table */}
      <div className="contributing-factors-section">
        <h4 className="factors-title">Contributing Evidence Factors ({factors.length})</h4>
        {factors.length === 0 ? (
          <p className="text-muted">All parameters within 1.0σ baseline envelope; zero risk factors active.</p>
        ) : (
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Factor Identifier</th>
                  <th>Observed Value / State</th>
                  <th>Diagnostic Rationale</th>
                </tr>
              </thead>
              <tbody>
                {factors.map((factor, idx) => (
                  <tr key={idx}>
                    <td className="font-mono font-bold">{factor.factor}</td>
                    <td className="font-mono">{factor.value}</td>
                    <td>{factor.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
