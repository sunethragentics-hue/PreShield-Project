import React from 'react';

interface HeaderProps {
  connected: boolean;
  lastUpdated: Date | null;
  autoRefresh: boolean;
  onToggleAutoRefresh: (val: boolean) => void;
  onManualRefresh: () => void;
  loading: boolean;
}

export const Header: React.FC<HeaderProps> = ({
  connected,
  lastUpdated,
  autoRefresh,
  onToggleAutoRefresh,
  onManualRefresh,
  loading,
}) => {
  return (
    <header className="header-container">
      {/* Top Banner Disclaimer */}
      <div className="disclaimer-banner">
        <div className="disclaimer-content">
          <span className="disclaimer-badge">DEMONSTRATION ONLY</span>
          <span className="disclaimer-text">
            <strong>RESEARCH &amp; SOFTWARE VALIDATION PROTOTYPE:</strong> This system demonstrates synthetic analytical state estimation, pipeline observability, and controlled baseline learning. It does <em>not</em> provide real-world flood forecasts, emergency management decisions, or live public alerts.
          </span>
        </div>
      </div>

      {/* Main App Bar */}
      <div className="app-bar">
        <div className="brand-section">
          <div className="brand-logo-mark">
            <span className="logo-shield">🛡️</span>
            <span className="logo-pulse"></span>
          </div>
          <div>
            <div className="brand-title-row">
              <h1 className="brand-title">PRE-SHIELD</h1>
              <span className="brand-tag">PHASES 1–10 VERIFIED</span>
              <span className="brand-tag tag-muted">SYNTHETIC SIMULATOR</span>
            </div>
            <p className="brand-subtitle">
              Predictive Self-Learning Pre-Disaster State &amp; Action-Window System
            </p>
          </div>
        </div>

        <div className="header-actions">
          {/* Connection Status */}
          <div className="status-pill">
            <span className={`status-indicator ${connected ? 'connected' : 'error'}`}></span>
            <span className="status-label">
              {connected ? 'Backend Online' : 'Connecting to API...'}
            </span>
          </div>

          {/* Last Update */}
          {lastUpdated && (
            <div className="timestamp-pill">
              <span className="timestamp-label">Updated:</span>
              <span className="timestamp-value">
                {lastUpdated.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
              </span>
            </div>
          )}

          {/* Auto Refresh Toggle */}
          <button
            id="auto-refresh-toggle"
            className={`btn btn-secondary ${autoRefresh ? 'active' : ''}`}
            onClick={() => onToggleAutoRefresh(!autoRefresh)}
            title="Toggle 5s automatic polling"
          >
            <span className={`refresh-dot ${autoRefresh ? 'spinning' : ''}`}>⚡</span>
            <span>{autoRefresh ? 'Auto 5s ON' : 'Auto OFF'}</span>
          </button>

          {/* Manual Refresh Button */}
          <button
            id="manual-refresh-btn"
            className="btn btn-primary"
            onClick={onManualRefresh}
            disabled={loading}
          >
            <span className={loading ? 'spinning' : ''}>🔄</span>
            <span>{loading ? 'Refreshing...' : 'Refresh'}</span>
          </button>
        </div>
      </div>
    </header>
  );
};
