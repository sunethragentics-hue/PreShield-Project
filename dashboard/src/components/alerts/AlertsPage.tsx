import React, { useState } from 'react';
import type { LocationItem } from '../../data/indiaLocations';
import type { ActiveEvent } from '../../types/dashboard';

export interface AlertsPageProps {
  currentLocation: LocationItem;
  activeEvents: ActiveEvent[];
  onChangeLocationClick: () => void;
}

export const AlertsPage: React.FC<AlertsPageProps> = ({
  currentLocation,
  activeEvents,
  onChangeLocationClick,
}) => {
  const [expandedAlertId, setExpandedAlertId] = useState<string | null>(null);
  const [filterMode, setFilterMode] = useState<'current' | 'all'>('current');
  const [showTechnicalForId, setShowTechnicalForId] = useState<string | null>(null);

  const displayedAlerts = filterMode === 'current'
    ? activeEvents.filter((a) => a.locationId === currentLocation.id || a.locationName.toLowerCase().includes(currentLocation.name.toLowerCase()))
    : activeEvents;

  return (
    <div className="ps-main-container">
      {/* Header */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          marginBottom: '20px',
          flexWrap: 'wrap',
          gap: '12px',
        }}
      >
        <div>
          <div style={{ fontSize: '13px', fontWeight: 700, color: 'var(--primary-emerald)', letterSpacing: '0.08em' }}>
            EARLY NOTIFICATIONS
          </div>
          <h1 style={{ fontSize: '24px', fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
            Alerts & Advisories
          </h1>
        </div>

        <button
          type="button"
          className="ps-location-pill"
          onClick={onChangeLocationClick}
        >
          <span className="ps-location-icon">📍</span>
          <span>{currentLocation.name}, {currentLocation.state}</span>
          <span className="ps-chevron">▼</span>
        </button>
      </div>

      {/* Filter Tabs */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '18px' }}>
        <button
          type="button"
          className={`ps-quick-pill ${filterMode === 'current' ? 'active' : ''}`}
          style={filterMode === 'current' ? { backgroundColor: 'var(--primary-emerald)', color: '#fff' } : {}}
          onClick={() => setFilterMode('current')}
        >
          {currentLocation.name} ({activeEvents.filter((a) => a.locationId === currentLocation.id || a.locationName.includes(currentLocation.name)).length})
        </button>
        <button
          type="button"
          className={`ps-quick-pill ${filterMode === 'all' ? 'active' : ''}`}
          style={filterMode === 'all' ? { backgroundColor: 'var(--primary-emerald)', color: '#fff' } : {}}
          onClick={() => setFilterMode('all')}
        >
          All Monitored Regions ({activeEvents.length})
        </button>
      </div>

      {/* Alert List or Clean Empty State */}
      {displayedAlerts.length === 0 ? (
        <div className="ps-state-container">
          <div className="ps-state-icon">🟢</div>
          <div className="ps-state-title">No active alerts</div>
          <div className="ps-state-desc">
            Everything looks normal. No alerts currently require your attention in {filterMode === 'current' ? currentLocation.name : 'the monitoring network'}.
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {displayedAlerts.map((alert) => {
            const isExpanded = expandedAlertId === alert.id;
            const isTechOpen = showTechnicalForId === alert.id;

            return (
              <div key={alert.id} className="ps-card" style={{ padding: '18px 20px' }}>
                <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '12px' }}>
                  <div style={{ display: 'flex', alignItems: 'flex-start', gap: '12px' }}>
                    <span style={{ fontSize: '24px', lineHeight: 1 }}>
                      {alert.severity === 'CRITICAL' ? '🔴' : '🟠'}
                    </span>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                        <h3 style={{ fontSize: '16px', fontWeight: 700, color: 'var(--text-primary)' }}>
                          {alert.status} - {alert.summary}
                        </h3>
                        <span
                          className="ps-trend-pill"
                          style={{
                            backgroundColor: alert.severity === 'CRITICAL' ? 'var(--risk-critical-bg)' : 'var(--risk-warning-bg)',
                            color: alert.severity === 'CRITICAL' ? 'var(--risk-critical-text)' : 'var(--risk-warning-text)',
                            fontSize: '11px',
                          }}
                        >
                          {alert.severity}
                        </span>
                      </div>
                      <div style={{ fontSize: '13px', color: 'var(--text-secondary)', marginTop: '3px' }}>
                        📍 {alert.locationName} • Detected {alert.updatedAt}
                      </div>
                    </div>
                  </div>

                  <button
                    type="button"
                    className="ps-details-toggle"
                    onClick={() => setExpandedAlertId(isExpanded ? null : alert.id)}
                  >
                    {isExpanded ? 'Close ▲' : 'Details ▼'}
                  </button>
                </div>

                {/* Expanded Clean View */}
                {isExpanded && (
                  <div className="ps-details-drawer" style={{ marginTop: '16px', paddingTop: '16px' }}>
                    <div style={{ marginBottom: '10px' }}>
                      <div style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                        What happened?
                      </div>
                      <p style={{ fontSize: '14px', color: 'var(--text-primary)', marginTop: '2px' }}>
                        {alert.affectedSensors && alert.affectedSensors.length > 0
                          ? `Measurements for ${alert.affectedSensors.map((s) => s.name).join(', ')} increased above historical baseline variance during the past hour.`
                          : 'Sensors indicate sustained upward trajectory exceeding baseline safety variance.'}
                      </p>
                    </div>

                    <div style={{ marginBottom: '10px' }}>
                      <div style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                        Recommended Action
                      </div>
                      <p style={{ fontSize: '14px', fontWeight: 600, color: 'var(--primary-emerald)', marginTop: '2px' }}>
                        Continue monitoring nearby drainage and water channels. No emergency evacuation required at this stage.
                      </p>
                    </div>

                    {/* Advanced Technical Details */}
                    <div>
                      <button
                        type="button"
                        style={{ fontSize: '12px', color: 'var(--text-muted)', textDecoration: 'underline' }}
                        onClick={() => setShowTechnicalForId(isTechOpen ? null : alert.id)}
                      >
                        {isTechOpen ? 'Hide Advanced Details ▲' : 'Advanced Details ▼'}
                      </button>

                      {isTechOpen && (
                        <div className="ps-advanced-section">
                          <div>Alert ID: `ALT-{alert.id}`</div>
                          <div>Location Ref: {alert.locationId}</div>
                          <div>Disaster Type: {alert.disasterType}</div>
                          <div>Affected Channels: {alert.affectedSensors.map((s) => `${s.name} (${s.trend})`).join(', ') || 'N/A'}</div>
                          <div>Dispatch Status: Notification generated successfully</div>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
