import React from 'react';
import type { AlertEvent, AWEAssessment } from '../api/types';

interface AlertEventPanelProps {
  alert: AlertEvent | null | undefined;
  awe: AWEAssessment | null | undefined;
}

export const AlertEventPanel: React.FC<AlertEventPanelProps> = ({ alert, awe }) => {
  const isSuppressed = alert?.status === 'SUPPRESSED' || (alert?.suppressed ?? false);

  return (
    <div className="alerts-and-windows-wrapper">
      {/* 1. Action Window Estimation (AWE) Card */}
      <div className="card awe-card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Action Window Estimation (AWE — Phase 5)</h3>
            <p className="card-subtitle">
              Calculates available response window before unmitigated impact threshold is reached
            </p>
          </div>
          <span className={`badge ${awe?.status === 'ESTIMATED' ? 'badge-warning' : 'badge-secondary'}`}>
            Status: {awe?.status || 'NOT_APPLICABLE'}
          </span>
        </div>

        <div className="awe-grid">
          <div className="awe-metric-box">
            <span className="awe-metric-label">Estimated Window Duration</span>
            <div className="awe-metric-value">
              <span className="number font-mono">
                {awe?.estimated_window_minutes !== null && awe?.estimated_window_minutes !== undefined
                  ? awe.estimated_window_minutes.toFixed(0)
                  : '—'}
              </span>
              <span className="unit">Minutes</span>
            </div>
            <span className="awe-subtext">Pre-disaster proactive intervention window</span>
          </div>

          <div className="awe-metric-box">
            <span className="awe-metric-label">Supporting RAI Score</span>
            <div className="awe-metric-value">
              <span className="number font-mono">
                {awe?.rai_score !== undefined ? (awe.rai_score * 100).toFixed(1) : '—'}%
              </span>
              <span className="unit">Score</span>
            </div>
            <span className="awe-subtext">Composite risk severity scaling</span>
          </div>

          <div className="awe-metric-box">
            <span className="awe-metric-label">Window Estimation Confidence</span>
            <div className="awe-metric-value">
              <span className="number font-mono">
                {awe?.confidence !== undefined ? `${(awe.confidence * 100).toFixed(0)}%` : '100%'}
              </span>
              <span className="unit">Confidence</span>
            </div>
            <span className="awe-subtext">Based on rate-of-change stability</span>
          </div>
        </div>
      </div>

      {/* 2. Synthetic Alert Event Card (Phase 6) */}
      <div className="card alert-event-card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Synthetic Operational Alert Event (Phase 6)</h3>
            <p className="card-subtitle">
              Internal simulated notification orchestration and anti-fatigue suppression logic
            </p>
          </div>
          {alert ? (
            <span className={`badge ${
              alert.severity === 'CRITICAL' ? 'badge-danger' :
              alert.severity === 'WARNING' ? 'badge-warning' : 'badge-info'
            }`}>
              {alert.severity} SEVERITY
            </span>
          ) : (
            <span className="badge badge-success">✓ NO ACTIVE ALERTS</span>
          )}
        </div>

        {!alert ? (
          <div className="empty-alert-state">
            <span className="empty-icon">🛡️</span>
            <h4>System Operating Within Normal Parameters</h4>
            <p className="text-muted">
              Current telemetry does not trip alert thresholds. Synthetic notification engine remains in idle monitoring mode.
            </p>
          </div>
        ) : (
          <div className="alert-details-content">
            {/* Metadata bar */}
            <div className="alert-meta-bar">
              <div className="meta-item">
                <span className="meta-lbl">Event ID:</span>
                <span className="meta-val font-mono">{alert.alert_id?.slice(0, 8)}...</span>
              </div>
              <div className="meta-item">
                <span className="meta-lbl">Trigger State:</span>
                <span className="meta-val font-mono font-bold">{alert.state}</span>
              </div>
              <div className="meta-item">
                <span className="meta-lbl">Created:</span>
                <span className="meta-val font-mono">
                  {alert.created_at ? new Date(alert.created_at).toLocaleTimeString() : 'Recent'}
                </span>
              </div>
              <div className="meta-item">
                <span className="meta-lbl">Dispatch Status:</span>
                <span className={`meta-val ${isSuppressed ? 'text-warning font-bold' : 'text-success font-bold'}`}>
                  {isSuppressed ? '⚠ SUPPRESSED' : '✓ DISPATCHED'}
                </span>
              </div>
            </div>

            {/* Suppression Warning Banner if Suppressed */}
            {isSuppressed && (
              <div className="alert-suppression-notice">
                <span className="notice-icon">⏳</span>
                <div>
                  <strong>Anti-Fatigue Suppression Active:</strong> This synthetic notification was suppressed to prevent operator fatigue (cooldown window active or deduplication match).
                </div>
              </div>
            )}

            {/* Channels & Recipients */}
            <div className="alert-channels-row">
              <span className="channels-title">Simulated Routing Channels:</span>
              <div className="channels-chips">
                {(alert.notification_channels || ['CONSOLE']).map((ch) => (
                  <span key={ch} className="channel-chip font-mono">
                    📡 {ch}
                  </span>
                ))}
              </div>
            </div>

            {/* Message and Rationale */}
            <div className="alert-recommendations-box">
              <h4 className="rec-title">{alert.title || 'Synthetic Alert Notice'}</h4>
              <p className="text-secondary text-sm mb-2">{alert.message}</p>
              <div className="rec-rationale">
                <strong>Primary Rationale:</strong> {alert.primary_rationale}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
