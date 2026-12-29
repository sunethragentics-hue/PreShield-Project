import React from 'react';
import type { EvidenceSnapshot, ParameterType } from '../api/types';

interface EvidenceSnapshotPanelProps {
  evidence: EvidenceSnapshot | null | undefined;
}

export const EvidenceSnapshotPanel: React.FC<EvidenceSnapshotPanelProps> = ({ evidence }) => {
  if (!evidence) {
    return (
      <div className="card">
        <p className="text-muted">No multi-sensor evidence snapshot available.</p>
      </div>
    );
  }

  const coveragePct = Math.round((evidence.coverage_ratio ?? 1.0) * 100);
  const available: ParameterType[] = evidence.available_parameters || [];
  const missing: ParameterType[] = evidence.missing_parameters || [];
  const anomalous: ParameterType[] = evidence.anomalous_parameters || [];

  return (
    <div className="card evidence-panel-card">
      <div className="card-header">
        <div>
          <h3 className="card-title">Multi-Sensor Evidence Aggregation (Phase 4B)</h3>
          <p className="card-subtitle">
            Cross-modality evidence fusion across physical telemetry parameters
          </p>
        </div>
        <span className={`badge ${coveragePct === 100 ? 'badge-success' : 'badge-warning'}`}>
          Coverage: {coveragePct}%
        </span>
      </div>

      {/* Coverage Bar */}
      <div className="evidence-coverage-row">
        <div className="progress-bar-bg">
          <div
            className={`progress-bar-fill ${coveragePct === 100 ? 'fill-success' : 'fill-warning'}`}
            style={{ width: `${coveragePct}%` }}
          ></div>
        </div>
        <span className="coverage-text font-mono">
          {available.length} Available / {available.length + missing.length} Expected
        </span>
      </div>

      {/* Parameters Matrix */}
      <div className="evidence-details-grid">
        {/* Available Channels */}
        <div className="evidence-col">
          <h4 className="evidence-col-title">Available Channels ({available.length})</h4>
          <div className="chips-list">
            {available.map((p: ParameterType) => (
              <div key={p} className="chip chip-available">
                <span className="chip-bullet">●</span>
                <span className="chip-name font-mono">{p}</span>
                <span className="chip-weight font-mono">VALID</span>
              </div>
            ))}
            {available.length === 0 && <span className="text-muted">None</span>}
          </div>
        </div>

        {/* Missing Channels */}
        <div className="evidence-col">
          <h4 className="evidence-col-title">Missing / Offline Channels ({missing.length})</h4>
          <div className="chips-list">
            {missing.length === 0 ? (
              <span className="badge badge-success">✓ 100% Sensor Network Active</span>
            ) : (
              missing.map((p: ParameterType) => (
                <div key={p} className="chip chip-missing">
                  <span className="chip-bullet">✕</span>
                  <span className="chip-name font-mono">{p}</span>
                  <span className="chip-weight">No Data</span>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Anomalous Channels */}
        <div className="evidence-col">
          <h4 className="evidence-col-title">Anomalous Signals ({anomalous.length})</h4>
          <div className="chips-list">
            {anomalous.length === 0 ? (
              <span className="badge badge-success">✓ Zero Anomalies Detected</span>
            ) : (
              anomalous.map((p: ParameterType) => (
                <div key={p} className="chip chip-anomalous">
                  <span className="chip-bullet">⚠</span>
                  <span className="chip-name font-mono">{p}</span>
                  <span className="chip-weight">Tripped Threshold</span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
