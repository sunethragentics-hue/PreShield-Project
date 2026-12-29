import React from 'react';
import type { LocationItem } from '../../data/indiaLocations';

export interface SettingsPageProps {
  currentLocation: LocationItem;
  currentTheme: 'light' | 'dark';
  onToggleTheme: () => void;
  autoRefresh: boolean;
  onToggleAutoRefresh: (val: boolean) => void;
  onChangeLocationClick: () => void;
}

export const SettingsPage: React.FC<SettingsPageProps> = ({
  currentLocation,
  currentTheme,
  onToggleTheme,
  autoRefresh,
  onToggleAutoRefresh,
  onChangeLocationClick,
}) => {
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
            PREFERENCES
          </div>
          <h1 style={{ fontSize: '24px', fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
            Application Settings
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

      <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', maxWidth: '640px' }}>
        {/* Theme Setting */}
        <div className="ps-card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div>
            <div style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-primary)' }}>Interface Theme</div>
            <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
              Currently using {currentTheme === 'light' ? 'Light' : 'Dark'} mode (Environmental palette)
            </div>
          </div>

          <button
            type="button"
            className="ps-btn ps-btn-secondary"
            onClick={onToggleTheme}
          >
            {currentTheme === 'light' ? '🌙 Switch to Dark' : '☀️ Switch to Light'}
          </button>
        </div>

        {/* Auto Refresh Setting */}
        <div className="ps-card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div>
            <div style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-primary)' }}>Live Sensor Telemetry Refresh</div>
            <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
              Automatically poll for updated sensor observations every 15 seconds
            </div>
          </div>

          <button
            type="button"
            className={`ps-btn ${autoRefresh ? 'ps-btn-primary' : 'ps-btn-secondary'}`}
            onClick={() => onToggleAutoRefresh(!autoRefresh)}
          >
            {autoRefresh ? 'Active (Auto)' : 'Manual Only'}
          </button>
        </div>

        {/* Units Preference */}
        <div className="ps-card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div>
            <div style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-primary)' }}>Measurement Units</div>
            <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
              Millimeters (mm) for precipitation, meters (m) for river stages
            </div>
          </div>

          <span className="ps-trend-pill normal" style={{ fontSize: '12px' }}>
            Metric (Standard)
          </span>
        </div>

        {/* Default Location */}
        <div className="ps-card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div>
            <div style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-primary)' }}>Monitored Location</div>
            <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
              📍 {currentLocation.name}, {currentLocation.state}
            </div>
          </div>

          <button
            type="button"
            className="ps-btn ps-btn-secondary"
            onClick={onChangeLocationClick}
          >
            Change Location
          </button>
        </div>
      </div>
    </div>
  );
};
