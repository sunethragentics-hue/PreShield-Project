import React from 'react';
import type { ActiveEvent } from '../../types/dashboard';

interface ActiveEventsPanelProps {
  events: ActiveEvent[];
  onOpenDetails: (locationId: string) => void;
}

export const ActiveEventsPanel: React.FC<ActiveEventsPanelProps> = ({
  events,
  onOpenDetails,
}) => {
  return (
    <div className="active-events-panel">
      <div className="panel-header-row">
        <div className="panel-title-group">
          <span className="panel-title-icon">🚨</span>
          <h3 className="panel-title">Active Events</h3>
        </div>
        <span className="panel-count-badge">
          {events.length} {events.length === 1 ? 'Location' : 'Locations'} Needing Attention
        </span>
      </div>

      {events.length === 0 ? (
        <div className="no-events-banner">
          <span className="no-events-icon">✓</span>
          <div className="no-events-body">
            <strong>All Monitored Locations Normal</strong>
            <p>No active hazard warnings or critical conditions detected across sensor networks.</p>
          </div>
        </div>
      ) : (
        <div className="active-events-grid">
          {events.map((event) => {
            const isCritical = event.severity === 'CRITICAL';
            return (
              <div
                key={event.id}
                className={`active-event-card ${isCritical ? 'event-critical' : 'event-warning'}`}
              >
                {/* Severity Badge & Location Name */}
                <div className="event-card-header">
                  <span className={`event-severity-pill ${isCritical ? 'pill-critical' : 'pill-warning'}`}>
                    {isCritical ? '🔴 CRITICAL' : '🟡 WARNING'}
                  </span>
                  <span className="event-time">{event.updatedAt}</span>
                </div>

                <div className="event-location-title">{event.locationName}</div>
                <div className="event-disaster-type">
                  {event.disasterType === 'FLOOD'
                    ? '🌧️ Flood Hazard'
                    : event.disasterType === 'EARTHQUAKE'
                    ? '🌎 Earthquake Hazard'
                    : '⛰️ Landslide Hazard'}
                </div>

                {/* Affected Sensor Conditions with Trend Arrows */}
                <div className="event-sensors-list">
                  {event.affectedSensors.map((sensor, idx) => (
                    <div key={idx} className="event-sensor-item">
                      <span className="sensor-name">{sensor.name}</span>
                      <span className="sensor-trend-arrow">
                        {sensor.trend === 'RISING' ? '↑' : sensor.trend === 'FALLING' ? '↓' : '→'}
                      </span>
                      {sensor.value && <span className="sensor-val-mini">{sensor.value}</span>}
                    </div>
                  ))}
                </div>

                {/* Action button */}
                <button
                  type="button"
                  className="event-details-btn"
                  onClick={() => onOpenDetails(event.locationId)}
                >
                  <span>View Details</span>
                  <span>→</span>
                </button>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
