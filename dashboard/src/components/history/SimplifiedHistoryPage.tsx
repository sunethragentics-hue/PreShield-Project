import React, { useState } from 'react';
import type { LocationItem } from '../../data/indiaLocations';
import type { HistoryEvent } from '../../types/dashboard';

export interface SimplifiedHistoryPageProps {
  currentLocation: LocationItem;
  historyEvents: HistoryEvent[];
  onChangeLocationClick: () => void;
}

export const SimplifiedHistoryPage: React.FC<SimplifiedHistoryPageProps> = ({
  currentLocation,
  historyEvents,
  onChangeLocationClick,
}) => {
  const [filterMode, setFilterMode] = useState<'current' | 'all'>('current');
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);

  const displayedEvents = filterMode === 'current'
    ? historyEvents.filter((e) => e.locationId === currentLocation.id || e.location.toLowerCase().includes(currentLocation.name.toLowerCase()))
    : historyEvents;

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
            EVENT TIMELINE
          </div>
          <h1 style={{ fontSize: '24px', fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
            Historical Log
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
          {currentLocation.name}
        </button>
        <button
          type="button"
          className={`ps-quick-pill ${filterMode === 'all' ? 'active' : ''}`}
          style={filterMode === 'all' ? { backgroundColor: 'var(--primary-emerald)', color: '#fff' } : {}}
          onClick={() => setFilterMode('all')}
        >
          All Recorded Events ({historyEvents.length})
        </button>
      </div>

      {/* History Timeline */}
      {displayedEvents.length === 0 ? (
        <div className="ps-state-container">
          <div className="ps-state-icon">📋</div>
          <div className="ps-state-title">No historical incidents</div>
          <div className="ps-state-desc">
            No hazard threshold events have been recorded for {currentLocation.name} during the active recording window.
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          {displayedEvents.map((evt) => {
            const isSelected = selectedEventId === evt.id;

            return (
              <div
                key={evt.id}
                className="ps-card"
                style={{ padding: '16px 20px', cursor: 'pointer' }}
                onClick={() => setSelectedEventId(isSelected ? null : evt.id)}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                    <span style={{ fontSize: '18px' }}>
                      {evt.severity === 'CRITICAL' ? '🔴' : evt.severity === 'WARNING' ? '🟠' : '🟢'}
                    </span>
                    <div>
                      <div style={{ fontSize: '14.5px', fontWeight: 700, color: 'var(--text-primary)' }}>
                        {evt.event}
                      </div>
                      <div style={{ fontSize: '12.5px', color: 'var(--text-secondary)' }}>
                        📍 {evt.location} • {evt.time}
                      </div>
                    </div>
                  </div>

                  <span
                    className="ps-trend-pill"
                    style={{
                      backgroundColor: evt.severity === 'CRITICAL' ? 'var(--risk-critical-bg)' : evt.severity === 'WARNING' ? 'var(--risk-warning-bg)' : 'var(--risk-safe-bg)',
                      color: evt.severity === 'CRITICAL' ? 'var(--risk-critical-text)' : evt.severity === 'WARNING' ? 'var(--risk-warning-text)' : 'var(--risk-safe-text)',
                      fontSize: '11px',
                    }}
                  >
                    {evt.status}
                  </span>
                </div>

                {isSelected && (
                  <div className="ps-details-drawer" style={{ marginTop: '12px', paddingTop: '12px' }}>
                    <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
                      {evt.description}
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
