import React from 'react';
import type { MonitoredLocation } from '../../types/dashboard';
import { formatRelativeTime, getTrendInfo } from '../../utils/formatters';

interface LocationDetailsModalProps {
  location: MonitoredLocation | null;
  isOpen: boolean;
  onClose: () => void;
  onViewOnMap: (loc: MonitoredLocation) => void;
  onOpenTechDetails?: (loc: MonitoredLocation) => void;
}

export const LocationDetailsModal: React.FC<LocationDetailsModalProps> = ({
  location,
  isOpen,
  onClose,
  onViewOnMap,
  onOpenTechDetails,
}) => {
  if (!isOpen || !location) return null;

  const isCritical = location.severity === 'CRITICAL';
  const isWarning = location.severity === 'WARNING';

  return (
    <div className="client-modal-backdrop" onClick={onClose}>
      <div
        className="client-modal-dialog"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
      >
        {/* Modal Header */}
        <div className="client-modal-header">
          <div>
            <div className="modal-category-label">
              {location.disasterType === 'FLOOD' ? '🌧️ Flood Monitoring' : '⛰️ Landslide Monitoring'} • {location.region}
            </div>
            <h2 className="modal-title">{location.name}</h2>
          </div>
          <button
            type="button"
            className="client-modal-close"
            onClick={onClose}
            aria-label="Close"
          >
            ✕
          </button>
        </div>

        {/* Status Highlight Banner */}
        <div
          className={`modal-status-banner ${
            isCritical ? 'banner-critical' : isWarning ? 'banner-warning' : 'banner-normal'
          }`}
        >
          <div className="banner-left">
            <span className="banner-icon">
              {isCritical ? '🔴' : isWarning ? '🟡' : '🟢'}
            </span>
            <div>
              <div className="banner-status-title">Current Status: {location.status}</div>
              <div className="banner-status-subtitle">
                Severity: <strong>{location.severity}</strong> • Last Updated {formatRelativeTime(location.lastUpdated)}
              </div>
            </div>
          </div>
          <div className="banner-trend-badge">
            Trend: <strong>{location.trend}</strong>
          </div>
        </div>

        {/* Modal Body */}
        <div className="client-modal-body">
          {/* Section 1: Sensor Conditions */}
          <div className="modal-section">
            <h4 className="modal-section-title">Sensor Conditions</h4>
            <div className="modal-sensors-table">
              {location.sensors.map((sensor) => {
                const trend = getTrendInfo(sensor.trend);
                return (
                  <div key={sensor.id} className="sensor-table-row">
                    <span className="sensor-col-name">{sensor.name}</span>
                    <span className="sensor-col-val">
                      {sensor.currentValue} {sensor.unit}
                    </span>
                    <span className="sensor-col-trend">
                      <span className={`trend-arrow ${trend.class}`}>{trend.arrow}</span> {trend.label}
                    </span>
                    <span
                      className={`sensor-col-status ${
                        sensor.isAnomaly ? 'status-anom' : 'status-ok'
                      }`}
                    >
                      {sensor.isAnomaly ? 'Anomaly Detected' : 'Normal'}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Section 2: Evidence Summary */}
          <div className="modal-section">
            <h4 className="modal-section-title">Evidence &amp; Analysis</h4>
            <div className="modal-evidence-grid">
              <div className="evidence-card">
                <span className="evidence-label">Coverage</span>
                <strong className="evidence-val text-success">
                  {location.evidenceCoverage}%
                </strong>
                <span className="evidence-sub">Sensor availability</span>
              </div>
              <div className="evidence-card">
                <span className="evidence-label">Anomalies</span>
                <strong
                  className={`evidence-val ${
                    location.anomalyCount > 0 ? 'text-amber' : 'text-success'
                  }`}
                >
                  {location.anomalyCount}
                </strong>
                <span className="evidence-sub">Active deviations</span>
              </div>
              <div className="evidence-card">
                <span className="evidence-label">Trend Direction</span>
                <strong
                  className={`evidence-val ${
                    location.trend === 'Rising' ? 'text-danger' : 'text-success'
                  }`}
                >
                  {location.trend === 'Rising' ? 'Worsening ↑' : 'Stable →'}
                </strong>
                <span className="evidence-sub">Overall trajectory</span>
              </div>
            </div>
          </div>

          {/* Section 3: Human-Readable Explanation */}
          <div className="modal-section explanation-section">
            <h4 className="modal-section-title">
              Why is this location in {location.status}?
            </h4>
            <div className="explanation-callout">
              <span className="explanation-quote">“</span>
              <p className="explanation-text">{location.whyExplanation || location.explanation}</p>
            </div>
          </div>
        </div>

        {/* Modal Footer Actions */}
        <div className="client-modal-footer">
          {/* Developer / Technical details access */}
          {onOpenTechDetails && (
            <button
              type="button"
              className="btn-modal-tech"
              onClick={() => {
                onClose();
                onOpenTechDetails(location);
              }}
              title="Open developer audit drawer"
            >
              ⚙️ Technical Details
            </button>
          )}

          <div className="footer-right-actions">
            <button
              type="button"
              className="btn-modal-secondary"
              onClick={onClose}
            >
              Close
            </button>
            <button
              type="button"
              className="btn-modal-primary"
              onClick={() => {
                onClose();
                onViewOnMap(location);
              }}
            >
              <span>View on Map</span>
              <span>🗺️</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
