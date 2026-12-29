import React from 'react';
import type { BaselineUpdateProposal } from '../api/types';

interface AdaptiveLearningPanelProps {
  proposals: BaselineUpdateProposal[] | null | undefined;
}

export const AdaptiveLearningPanel: React.FC<AdaptiveLearningPanelProps> = ({ proposals }) => {
  const proposalList = proposals || [];

  return (
    <div className="card learning-panel-card">
      <div className="card-header">
        <div>
          <h3 className="card-title">Adaptive Baseline &amp; Controlled Learning (Phase 7)</h3>
          <p className="card-subtitle">
            Controlled continuous model updating with strict mathematical gatekeeping and drift boundaries
          </p>
        </div>
        <span className="badge badge-info font-mono">
          {proposalList.length} Active Update Proposal(s)
        </span>
      </div>

      {/* Overview stats */}
      <div className="learning-gates-banner">
        <div className="gate-item">
          <span className="gate-icon">🛡️</span>
          <div>
            <div className="gate-name">Quality Gate</div>
            <div className="gate-status text-success">Strict Validation Filter</div>
          </div>
        </div>
        <div className="gate-item">
          <span className="gate-icon">📊</span>
          <div>
            <div className="gate-name">Min Sample Gate</div>
            <div className="gate-status text-success">N ≥ 5 Non-Anomalous</div>
          </div>
        </div>
        <div className="gate-item">
          <span className="gate-icon">⚖️</span>
          <div>
            <div className="gate-name">Max Drift Gate</div>
            <div className="gate-status text-success">Bounded Delta ≤ 20%</div>
          </div>
        </div>
        <div className="gate-item">
          <span className="gate-icon">🔗</span>
          <div>
            <div className="gate-name">Version Lineage</div>
            <div className="gate-status text-info">Immutable Chaining</div>
          </div>
        </div>
      </div>

      {/* Proposals List */}
      <div className="proposals-container">
        <h4 className="proposals-title">Candidate Baseline Update Proposals</h4>
        {proposalList.length === 0 ? (
          <div className="empty-proposals">
            <p className="text-muted">
              No baseline update proposals generated during this evaluation. Candidates must pass non-anomalous quality thresholds before entering the proposal pipeline.
            </p>
          </div>
        ) : (
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Parameter</th>
                  <th>Existing (μ ± σ)</th>
                  <th>Proposed (μ ± σ)</th>
                  <th>Sample Count</th>
                  <th>Mean Shift</th>
                  <th>Proposal Status</th>
                  <th>Deterministic Approval</th>
                </tr>
              </thead>
              <tbody>
                {proposalList.map((prop, idx) => {
                  const existMean = prop.existing_mean ?? prop.existing_statistics?.mean ?? 0;
                  const existStd = prop.existing_std ?? prop.existing_statistics?.std ?? 0;
                  const propMean = prop.proposed_mean ?? prop.proposed_statistics?.mean ?? 0;
                  const propStd = prop.proposed_std ?? prop.proposed_statistics?.std ?? 0;
                  const shift = existMean > 0 ? ((propMean - existMean) / existMean) * 100 : 0;
                  const sampleCount = prop.sample_count ?? prop.proposed_statistics?.count ?? 0;
                  const isApproved = prop.approved ?? false;

                  return (
                    <tr key={prop.proposal_id || idx}>
                      <td className="font-mono font-bold">{prop.parameter}</td>
                      <td className="font-mono">{existMean.toFixed(2)} ± {existStd.toFixed(2)}</td>
                      <td className="font-mono">{propMean.toFixed(2)} ± {propStd.toFixed(2)}</td>
                      <td className="font-mono">{sampleCount} samples</td>
                      <td className="font-mono">
                        <span className={Math.abs(shift) > 10 ? 'text-warning' : 'text-success'}>
                          {shift > 0 ? `+${shift.toFixed(1)}%` : `${shift.toFixed(1)}%`}
                        </span>
                      </td>
                      <td>
                        <span className={`badge ${isApproved ? 'badge-success' : 'badge-secondary'}`}>
                          {prop.status || (isApproved ? 'APPROVED' : 'PENDING')}
                        </span>
                      </td>
                      <td>
                        <span className="font-mono font-bold text-success">
                          {isApproved ? '✓ Gated Passed' : 'Pending Verification'}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
