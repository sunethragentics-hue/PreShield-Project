import React from 'react';
import type { MonitoredLocation, SensorCondition } from '../../types/dashboard';
import { Sparkline } from '../common/Sparkline';
import { getTrendInfo } from '../../utils/formatters';

interface SensorConditionsPanelProps {
  location: MonitoredLocation | null;
  onSelectLocation?: (locationId: string) => void;
  availableLocations?: MonitoredLocation[];
}

export const SensorConditionsPanel: React.FC<SensorConditionsPanelProps> = ({
  location,
  onSelectLocation,
  availableLocations = [],
}) => {
  if (!location) {
    return (
      <div className="sensor-conditions-panel">
        <div className="panel-loading">Select a location to inspect sensor telemetry.</div>
      </div>
    );
  }

  return (
    <div className="sensor-conditions-panel">
      {/* Header with location selector */}
      <div className="panel-header-row">
        <div>
          <div className="panel-title-group">
            <span className="panel-title-icon">📡</span>
            <h3 className="panel-title">Current Sensor Conditions</h3>
          </div>
          <p className="panel-subtitle">
            Live telemetry for <strong>{location.name}</strong> ({location.disasterType} monitoring)
          </p>
        </div>

        {availableLocations.length > 0 && (
          <div className="panel-action-group">
            <span className="select-label">Location:</span>
            <select
              className="location-select"
              value={location.id}
              onChange={(e) => onSelectLocation?.(e.target.value)}
            >
              {availableLocations.map((loc) => (
                <option key={loc.id} value={loc.id}>
                  {loc.shortName} ({loc.severity})
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* Visual Cards Grid for Sensors */}
      <div className="sensor-cards-grid">
        {location.sensors.map((sensor: SensorCondition) => {
          const trend = getTrendInfo(sensor.trend);
          const isWarning = sensor.status === 'WARNING';
          const isCritical = sensor.status === 'CRITICAL';
          const sparkColor = isCritical ? '#ef4444' : isWarning ? '#f59e0b' : '#10b981';

          return (
            <div
              key={sensor.id}
              className={`sensor-condition-card ${
                isCritical ? 'card-critical-border' : isWarning ? 'card-warning-border' : ''
              }`}
            >
              <div className="sensor-card-top">
                <span className="sensor-type-name">{sensor.name}</span>
                <span
                  className={`sensor-status-badge ${
                    isCritical
                      ? 'badge-critical'
                      : isWarning
                      ? 'badge-warning'
                      : 'badge-normal'
                  }`}
                >
                  {sensor.isAnomaly ? 'Anomalous' : 'Normal'}
                </span>
              </div>

              <div className="sensor-card-middle">
                <div className="sensor-value-group">
                  <span className="sensor-current-val">{sensor.currentValue}</span>
                  <span className="sensor-unit">{sensor.unit}</span>
                </div>
                {/* Mini Sparkline Chart */}
                <div className="sensor-sparkline-wrap">
                  <Sparkline data={sensor.history} color={sparkColor} width={85} height={28} />
                </div>
              </div>

              <div className="sensor-card-bottom">
                <div className="sensor-trend-badge">
                  <span className={`trend-arrow ${trend.class}`}>{trend.arrow}</span>
                  <span className="trend-text">{trend.label}</span>
                </div>
                <span className="sensor-history-note">
                  {sensor.history.length} samples evaluated
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
