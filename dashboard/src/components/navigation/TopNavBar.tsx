import React from 'react';
import type { TabId } from '../../types/dashboard';

interface TopNavBarProps {
  activeTab: TabId;
  onSelectTab: (tab: TabId) => void;
  connected: boolean;
  activeEventsCount?: number;
  onOpenTechDrawer?: () => void;
  autoRefresh?: boolean;
  onToggleAutoRefresh?: (val: boolean) => void;
  onManualRefresh?: () => void;
  loading?: boolean;
}

export const TopNavBar: React.FC<TopNavBarProps> = ({
  activeTab,
  onSelectTab,
  connected,
  activeEventsCount = 0,
  onOpenTechDrawer,
  autoRefresh = true,
  onToggleAutoRefresh,
  onManualRefresh,
  loading = false,
}) => {
  const navTabs: { id: TabId; label: string; icon: string; badge?: number }[] = [
    { id: 'overview', label: 'Overview', icon: '📊' },
    { id: 'map', label: 'Map', icon: '🗺️' },
    { id: 'disasters', label: 'Disasters', icon: '🌧️', badge: activeEventsCount > 0 ? activeEventsCount : undefined },
    { id: 'sensors', label: 'Sensors', icon: '📡' },
    { id: 'history', label: 'History', icon: '⏱️' },
  ];

  return (
    <header className="client-navbar">
      {/* Subtle Prototype Disclaimer Bar */}
      <div className="client-disclaimer-strip">
        <span className="prototype-pill">PROTOTYPE • SIMULATED SENSOR DATA</span>
        <span className="prototype-text">
          Predictive hazard simulation demonstration. Software testbed verified on canonical telemetry.
        </span>
      </div>

      {/* Main Navbar */}
      <div className="client-navbar-main">
        {/* Brand Logo & Name */}
        <div className="client-brand-group" onClick={() => onSelectTab('overview')} style={{ cursor: 'pointer' }}>
          <div className="client-logo-icon">🛡️</div>
          <div>
            <div className="client-brand-title">PRE-SHIELD</div>
            <div className="client-brand-subtitle">
              Predictive Pre-Disaster Early Action System
            </div>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav className="client-nav-links">
          {navTabs.map((tab) => {
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                id={`tab-${tab.id}`}
                className={`client-nav-btn ${isActive ? 'active' : ''}`}
                onClick={() => onSelectTab(tab.id)}
              >
                <span className="client-nav-icon">{tab.icon}</span>
                <span>{tab.label}</span>
                {tab.badge !== undefined && (
                  <span className="client-nav-badge">{tab.badge}</span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Right Side Status & Actions */}
        <div className="client-nav-actions">
          {/* System Status Indicator */}
          <div className="system-status-indicator">
            <span className={`status-dot ${connected ? 'online' : 'offline'}`}></span>
            <span className="status-text">
              System Status: <strong>{connected ? 'ONLINE' : 'CONNECTING...'}</strong>
            </span>
          </div>

          {/* Auto Refresh Toggle */}
          {onToggleAutoRefresh && (
            <button
              type="button"
              className={`client-ctrl-btn ${autoRefresh ? 'active' : ''}`}
              onClick={() => onToggleAutoRefresh(!autoRefresh)}
              title={autoRefresh ? 'Auto 5s Polling ON' : 'Auto Polling OFF'}
            >
              <span>{autoRefresh ? '⚡' : '⏸️'}</span>
            </button>
          )}

          {/* Quick Refresh */}
          {onManualRefresh && (
            <button
              type="button"
              className="client-ctrl-btn"
              onClick={onManualRefresh}
              disabled={loading}
              title="Refresh telemetry"
            >
              <span className={loading ? 'spinning' : ''}>🔄</span>
            </button>
          )}

          {/* Technical Details Toggle */}
          {onOpenTechDrawer && (
            <button
              type="button"
              className="client-tech-btn"
              onClick={onOpenTechDrawer}
              title="Inspect S0-S5 state machine, RAI, AWE, and pipeline trace"
            >
              <span>⚙️ Technical Details</span>
            </button>
          )}
        </div>
      </div>
    </header>
  );
};
