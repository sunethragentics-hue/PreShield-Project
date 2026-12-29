import React, { useState } from 'react';
import type { LocationItem } from '../../data/indiaLocations';
import type { DisasterType } from '../../api/types';

export interface SystemStatusPageProps {
  currentLocation: LocationItem;
  connected: boolean;
  lastUpdated: Date | null;
  loading: boolean;
  onRefresh: () => Promise<void>;
  onTriggerDemo?: (disasterType: DisasterType) => Promise<void>;
  onChangeLocationClick: () => void;
}

export const SystemStatusPage: React.FC<SystemStatusPageProps> = ({
  currentLocation,
  connected,
  lastUpdated,
  loading,
  onRefresh,
  onTriggerDemo,
  onChangeLocationClick,
}) => {
  const [showDeveloperSandbox, setShowDeveloperSandbox] = useState<boolean>(false);
  const [isSimulating, setIsSimulating] = useState<boolean>(false);

  const handleRunDemo = async (type: DisasterType) => {
    if (!onTriggerDemo) return;
    setIsSimulating(true);
    try {
      await onTriggerDemo(type);
    } finally {
      setIsSimulating(false);
    }
  };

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
            INFRASTRUCTURE HEALTH
          </div>
          <h1 style={{ fontSize: '24px', fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
            System Status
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

      {/* Main Status Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        {/* Backend API */}
        <div className="ps-card">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
            <div style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-primary)' }}>
              Backend API Server
            </div>
            <span
              className="ps-trend-pill"
              style={{
                backgroundColor: connected ? 'var(--risk-safe-bg)' : 'var(--risk-watch-bg)',
                color: connected ? 'var(--risk-safe-text)' : 'var(--risk-watch-text)',
                fontSize: '11px',
              }}
            >
              {connected ? '🟢 Connected' : '🟡 Local Mode'}
            </span>
          </div>
          <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
            Endpoint: <code>http://127.0.0.1:8000</code>
          </div>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
            {connected
              ? 'Real-time telemetry and analytical inference pipeline online.'
              : 'Demonstration data adapter active with zero downtime fallback.'}
          </div>
        </div>

        {/* Sync Status */}
        <div className="ps-card">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
            <div style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-primary)' }}>
              Data Synchronization
            </div>
            <span className="ps-trend-pill normal" style={{ fontSize: '11px' }}>
              Active
            </span>
          </div>
          <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
            Last Synced: {lastUpdated ? lastUpdated.toLocaleTimeString() : 'Just now'}
          </div>
          <div style={{ marginTop: '12px' }}>
            <button
              type="button"
              className="ps-btn ps-btn-secondary"
              style={{ fontSize: '12.5px', padding: '6px 14px' }}
              onClick={onRefresh}
              disabled={loading}
            >
              {loading ? 'Refreshing...' : '🔄 Sync Latest Data'}
            </button>
          </div>
        </div>

        {/* Model Pipeline */}
        <div className="ps-card">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
            <div style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-primary)' }}>
              Prediction Engine
            </div>
            <span className="ps-trend-pill normal" style={{ fontSize: '11px' }}>
              Nominal
            </span>
          </div>
          <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
            Algorithms: Hydro-Temporal Baseline &amp; Earth Wake Seismic Grid
          </div>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
            Self-adaptive thresholds &amp; automated hazard window estimation.
          </div>
        </div>
      </div>

      {/* Progressive Disclosure: Developer Simulation Sandbox */}
      <div className="ps-card">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div>
            <div style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-primary)' }}>
              Auditor &amp; Demonstration Sandbox
            </div>
            <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
              Optional developer tools to test simulated flood surges and seismic events.
            </div>
          </div>

          <button
            type="button"
            className="ps-details-toggle"
            onClick={() => setShowDeveloperSandbox(!showDeveloperSandbox)}
          >
            {showDeveloperSandbox ? 'Hide Controls ▲' : 'Open Sandbox ▼'}
          </button>
        </div>

        {showDeveloperSandbox && (
          <div className="ps-details-drawer">
            <div style={{ fontSize: '13px', color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Inject a deterministic scenario into 📍 {currentLocation.name}:
            </div>

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
              <button
                type="button"
                className="ps-btn ps-btn-secondary"
                disabled={isSimulating}
                onClick={() => handleRunDemo('FLOOD')}
              >
                🌊 Test Flood Surge Scenario
              </button>

              <button
                type="button"
                className="ps-btn ps-btn-secondary"
                disabled={isSimulating}
                onClick={() => handleRunDemo('LANDSLIDE')}
              >
                ⛰️ Test Landslide Slope Scenario
              </button>

              <button
                type="button"
                className="ps-btn ps-btn-secondary"
                disabled={isSimulating}
                onClick={() => handleRunDemo('EARTHQUAKE')}
              >
                ⚡ Test Earth Wake Seismic Scenario
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
