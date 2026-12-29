import React from 'react';
import type { PipelineResult, AnomalyAssessment } from '../api/types';

interface TopStatusCardsProps {
  result: PipelineResult | null;
}

export const TopStatusCards: React.FC<TopStatusCardsProps> = ({ result }) => {
  if (!result) {
    return (
      <div className="status-cards-grid">
        <div className="card loading-card">Loading system status...</div>
      </div>
    );
  }

  const { state_assessment, anomaly_assessments, evidence_snapshot, rai_assessment, awe_assessment, alert_event } = result;

  // 1. State Level
  const stateLevel = state_assessment?.state || state_assessment?.current_state || 'S0';
  const stateColorClass = `state-badge-${stateLevel.toLowerCase()}`;
  const stateDescriptions: Record<string, string> = {
    S0: 'Baseline Normal',
    S1: 'Early Advisory',
    S2: 'Active Alert',
    S3: 'Pre-Action Ready',
    S4: 'Protective Action',
    S5: 'Severe Emergency',
  };

  // 2. Anomaly summary
  const anomalyList: AnomalyAssessment[] = Array.isArray(anomaly_assessments)
    ? anomaly_assessments
    : Object.values(anomaly_assessments || {});
  const anomalousCount = anomalyList.filter((a) => a.is_anomaly).length;
  const maxZScore = anomalyList.reduce((max: number, a: AnomalyAssessment) => Math.max(max, Math.abs(a.z_score || 0)), 0);

  // 3. Evidence Coverage
  const availableCount = evidence_snapshot?.available_parameters?.length || 0;
  const missingCount = evidence_snapshot?.missing_parameters?.length || 0;
  const totalChannels = availableCount + missingCount;
  const coverageRatio = evidence_snapshot?.coverage_ratio !== undefined 
    ? Math.round(evidence_snapshot.coverage_ratio * 100) 
    : 100;

  // 4. RAI Score
  const raiScore = rai_assessment?.rai_score ?? 0.0;
  const raiPercent = Math.min(100, Math.round(raiScore * 100));
  const raiTier = raiScore > 0.7 ? 'CRITICAL' : raiScore > 0.4 ? 'ELEVATED' : 'NORMAL';

  // 5. AWE Status
  const aweWindowMinutes = awe_assessment?.estimated_window_minutes ?? awe_assessment?.compressed_window_minutes ?? 0;
  const aweStatus = awe_assessment?.status || 'CLOSED';

  // 6. Alert Level
  const alertSeverity = alert_event?.severity || 'NONE';
  const isSuppressed = alert_event?.status === 'SUPPRESSED' || (alert_event?.suppressed ?? false);

  return (
    <div className="status-cards-grid">
      {/* 1. Hazard State Card */}
      <div className="card status-card">
        <div className="card-header">
          <span className="card-label">Hazard State Machine</span>
          <span className={`badge ${stateColorClass}`}>{stateLevel}</span>
        </div>
        <div className="card-primary-value">
          <span className="value-number">{stateLevel}</span>
          <span className="value-label">{stateDescriptions[stateLevel] || 'Evaluating'}</span>
        </div>
        <div className="card-footer">
          <span className="footer-meta">
            From: <code>{state_assessment?.previous_state || 'None'}</code> → <code>{stateLevel}</code>
          </span>
          <span className="status-pill-subtle text-success">
            {state_assessment?.state_changed ? '✓ State Transitioned' : '● State Steady'}
          </span>
        </div>
      </div>

      {/* 2. Anomaly Detection Card */}
      <div className="card status-card">
        <div className="card-header">
          <span className="card-label">Anomaly Status</span>
          <span className={`badge ${anomalousCount > 0 ? 'badge-danger' : 'badge-success'}`}>
            {anomalousCount > 0 ? `${anomalousCount} Anomalous` : 'All Normal'}
          </span>
        </div>
        <div className="card-primary-value">
          <span className="value-number">{anomalousCount}/{totalChannels || 3}</span>
          <span className="value-label">Channels Tripped</span>
        </div>
        <div className="card-footer">
          <span className="footer-meta">Peak Deviation:</span>
          <span className="footer-value font-mono">
            {maxZScore > 0 ? `${maxZScore.toFixed(2)}σ` : '0.00σ'}
          </span>
        </div>
      </div>

      {/* 3. Multi-Sensor Evidence Coverage Card */}
      <div className="card status-card">
        <div className="card-header">
          <span className="card-label">Telemetry Coverage</span>
          <span className="badge badge-info">{coverageRatio}%</span>
        </div>
        <div className="card-primary-value">
          <span className="value-number">{availableCount}/{totalChannels || 3}</span>
          <span className="value-label">Parameters Ingested</span>
        </div>
        <div className="card-footer">
          <span className="footer-meta">Missing:</span>
          <span className="footer-value font-mono">
            {missingCount === 0 ? 'None (Full Integrity)' : `${missingCount} Sensor(s)`}
          </span>
        </div>
      </div>

      {/* 4. Risk Assessment Index (RAI) Card */}
      <div className="card status-card">
        <div className="card-header">
          <span className="card-label">Risk Assessment Index</span>
          <span className={`badge ${raiTier === 'CRITICAL' ? 'badge-danger' : raiTier === 'ELEVATED' ? 'badge-warning' : 'badge-success'}`}>
            {raiTier}
          </span>
        </div>
        <div className="card-primary-value">
          <span className="value-number">{raiScore.toFixed(2)}</span>
          <span className="value-label">Composite RAI</span>
        </div>
        <div className="card-footer">
          <div className="progress-bar-bg" title={`RAI: ${(raiScore * 100).toFixed(1)}%`}>
            <div
              className={`progress-bar-fill ${raiTier === 'CRITICAL' ? 'fill-danger' : raiTier === 'ELEVATED' ? 'fill-warning' : 'fill-success'}`}
              style={{ width: `${raiPercent}%` }}
            ></div>
          </div>
        </div>
      </div>

      {/* 5. Action Window Estimation (AWE) Card */}
      <div className="card status-card">
        <div className="card-header">
          <span className="card-label">Action Window (AWE)</span>
          <span className={`badge ${aweStatus === 'ESTIMATED' ? 'badge-warning' : 'badge-secondary'}`}>
            {aweStatus}
          </span>
        </div>
        <div className="card-primary-value">
          <span className="value-number">{aweWindowMinutes ? aweWindowMinutes.toFixed(0) : '0'}</span>
          <span className="value-label">Minutes Actionable</span>
        </div>
        <div className="card-footer">
          <span className="footer-meta">Window Status:</span>
          <span className="footer-value font-mono">{aweStatus}</span>
        </div>
      </div>

      {/* 6. Synthetic Alert Event Card */}
      <div className="card status-card">
        <div className="card-header">
          <span className="card-label">Synthetic Alert Event</span>
          <span className={`badge ${alertSeverity === 'CRITICAL' || alertSeverity === 'WARNING' ? 'badge-danger' : alertSeverity === 'INFO' ? 'badge-info' : 'badge-secondary'}`}>
            {alertSeverity}
          </span>
        </div>
        <div className="card-primary-value">
          <span className="value-number">{alertSeverity}</span>
          <span className="value-label">
            {isSuppressed ? 'Suppressed (Cooldown)' : alert_event ? 'Dispatched' : 'Idle'}
          </span>
        </div>
        <div className="card-footer">
          <span className="footer-meta">Channels:</span>
          <span className="footer-value">
            {alert_event?.notification_channels?.join(', ') || 'Internal Only'}
          </span>
        </div>
      </div>
    </div>
  );
};
