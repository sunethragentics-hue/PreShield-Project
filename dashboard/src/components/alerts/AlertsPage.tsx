import React, { useState } from 'react';
import type { LocationItem } from '../../data/indiaLocations';
import type { ActiveEvent, HistoryEvent } from '../../types/dashboard';
import { getSimpleActions, LEVEL_META, normalizeLevel } from '../../utils/simpleStatus';

export interface AlertsPageProps {
  currentLocation: LocationItem;
  activeEvents: ActiveEvent[];
  historyEvents?: HistoryEvent[];
  onChangeLocationClick: () => void;
}

export const AlertsPage: React.FC<AlertsPageProps> = ({
  currentLocation,
  activeEvents,
  historyEvents = [],
}) => {
  const [scope, setScope] = useState<'city' | 'all'>('all');

  const visibleAlerts =
    scope === 'city'
      ? activeEvents.filter(
          (a) =>
            a.locationId === currentLocation.id ||
            a.locationName.toLowerCase().includes(currentLocation.name.toLowerCase())
        )
      : activeEvents;

  const visibleHistory =
    scope === 'city'
      ? historyEvents.filter(
          (h) =>
            h.locationId === currentLocation.id ||
            h.location.toLowerCase().includes(currentLocation.name.toLowerCase())
        )
      : historyEvents;

  return (
    <div className="sui-container">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12, marginBottom: 20 }}>
        <h1 style={{ margin: 0, fontSize: 26, fontWeight: 800, letterSpacing: '-0.02em' }}>Alerts</h1>

        <div className="sui-seg-group">
          <button
            type="button"
            className={`sui-seg-btn ${scope === 'all' ? 'active' : ''}`}
            onClick={() => setScope('all')}
          >
            All cities ({activeEvents.length})
          </button>
          <button
            type="button"
            className={`sui-seg-btn ${scope === 'city' ? 'active' : ''}`}
            onClick={() => setScope('city')}
          >
            {currentLocation.name}
          </button>
        </div>
      </div>

      {/* Active Alerts */}
      {visibleAlerts.length === 0 ? (
        <div className="sui-empty">
          <div style={{ fontSize: 42, marginBottom: 10 }}>🟢</div>
          <div style={{ fontSize: 20, fontWeight: 700, marginBottom: 4 }}>All clear</div>
          <div style={{ fontSize: 14.5, color: 'var(--sui-text-soft)' }}>
            No active alerts right now.
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {visibleAlerts.map((alert) => {
            const level = normalizeLevel(alert.severity);
            const meta = LEVEL_META[level];
            const firstTip = getSimpleActions(level, alert.disasterType)[0];

            return (
              <div key={alert.id} className={`sui-alert-row ${level}`}>
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: 14 }}>
                  <span style={{ fontSize: 26, lineHeight: 1.1 }}>{meta.emoji}</span>
                  <div>
                    <div style={{ fontSize: 16.5, fontWeight: 700, color: 'var(--sui-text)' }}>
                      {alert.locationName} — {meta.label}
                    </div>
                    <div style={{ fontSize: 13.5, color: 'var(--sui-text-soft)', marginTop: 3 }}>
                      {alert.disasterType === 'FLOOD' ? '🌊 Flood' : alert.disasterType === 'LANDSLIDE' ? '⛰️ Landslide' : '⚡ Quake'}
                      {firstTip ? ` · ${firstTip.text}` : ''}
                    </div>
                  </div>
                </div>

                <span className={`sui-pill ${level}`}>{meta.shortLabel}</span>
              </div>
            );
          })}
        </div>
      )}

      {/* Simple Recent Updates */}
      {visibleHistory.length > 0 && (
        <>
          <div className="sui-section-head">
            <h2 className="sui-section-title">Recent updates</h2>
          </div>

          <div className="sui-card" style={{ padding: 0, overflow: 'hidden' }}>
            {visibleHistory.slice(0, 6).map((evt, idx) => {
              const level = normalizeLevel(evt.severity);
              const meta = LEVEL_META[level];
              return (
                <div
                  key={evt.id}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: 12,
                    padding: '14px 20px',
                    borderBottom: idx === Math.min(visibleHistory.length, 6) - 1 ? 'none' : '1px solid var(--sui-border)',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <span>{meta.emoji}</span>
                    <div>
                      <div style={{ fontSize: 14.5, fontWeight: 600 }}>
                        {evt.location} · {evt.event}
                      </div>
                      <div style={{ fontSize: 12.5, color: 'var(--sui-text-muted)' }}>
                        {evt.time}
                      </div>
                    </div>
                  </div>

                  <span className={`sui-pill ${level}`}>{meta.shortLabel}</span>
                </div>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
};
