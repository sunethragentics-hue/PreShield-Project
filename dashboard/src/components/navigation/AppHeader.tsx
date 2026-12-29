import React, { useState, useRef, useEffect } from 'react';
import type { LocationItem } from '../../data/indiaLocations';
import { searchLocations, PRIMARY_MONITORED_LOCATIONS } from '../../data/indiaLocations';

export type MainTabType = 'overview' | 'map' | 'earthwake' | 'alerts' | 'sensors' | 'history' | 'status' | 'settings';

export interface AppHeaderProps {
  currentLocation: LocationItem;
  activeTab: MainTabType;
  onSelectTab: (tab: MainTabType) => void;
  onChangeLocation: (loc: LocationItem) => void;
  onReturnToLanding: () => void;
  activeAlertsCount: number;
  currentTheme: 'light' | 'dark';
  onToggleTheme: () => void;
  connected: boolean;
}

export const AppHeader: React.FC<AppHeaderProps> = ({
  currentLocation,
  activeTab,
  onSelectTab,
  onChangeLocation,
  onReturnToLanding,
  activeAlertsCount,
  currentTheme,
  onToggleTheme,
  connected,
}) => {
  const [isLocationModalOpen, setIsLocationModalOpen] = useState(false);
  const [isMoreMenuOpen, setIsMoreMenuOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const moreMenuRef = useRef<HTMLDivElement>(null);

  // Close dropdown on outside click
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (moreMenuRef.current && !moreMenuRef.current.contains(event.target as Node)) {
        setIsMoreMenuOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const searchResults = searchQuery ? searchLocations(searchQuery) : [];

  const handleSelectSearchResult = (result: ReturnType<typeof searchLocations>[0]) => {
    const found = PRIMARY_MONITORED_LOCATIONS.find((l) => l.id === result.id);
    if (found) {
      onChangeLocation(found);
      setIsLocationModalOpen(false);
      setSearchQuery('');
    } else {
      // Map state result to location
      const locInState = PRIMARY_MONITORED_LOCATIONS.find((l) => l.stateCode === result.stateCode) || PRIMARY_MONITORED_LOCATIONS[0];
      onChangeLocation(locInState);
      setIsLocationModalOpen(false);
      setSearchQuery('');
    }
  };

  const isMoreActive = ['sensors', 'history', 'status', 'settings'].includes(activeTab);

  return (
    <>
      <header className="ps-topbar">
        <div className="ps-topbar-inner">
          {/* Brand & Location Selector */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
            <div className="ps-brand" onClick={onReturnToLanding} title="PRE-SHIELD Home">
              <div className="ps-brand-badge">🛡️</div>
              <span className="ps-brand-title">PRE-SHIELD</span>
            </div>

            {/* Current Location Pill */}
            <button
              type="button"
              className="ps-location-pill"
              onClick={() => setIsLocationModalOpen(true)}
              title="Click to change monitored location"
            >
              <span className="ps-location-icon">📍</span>
              <span>{currentLocation.name}, {currentLocation.state}</span>
              <span className="ps-chevron">▼</span>
            </button>
          </div>

          {/* Minimal Desktop Navigation */}
          <nav className="ps-nav" aria-label="Main Navigation">
            <button
              type="button"
              className={`ps-nav-link ${activeTab === 'overview' ? 'active' : ''}`}
              onClick={() => onSelectTab('overview')}
            >
              Overview
            </button>

            <button
              type="button"
              className={`ps-nav-link ${activeTab === 'map' ? 'active' : ''}`}
              onClick={() => onSelectTab('map')}
            >
              Map
            </button>

            <button
              type="button"
              className={`ps-nav-link ${activeTab === 'earthwake' ? 'active' : ''}`}
              onClick={() => onSelectTab('earthwake')}
            >
              Earth Wake
            </button>

            <button
              type="button"
              className={`ps-nav-link ${activeTab === 'alerts' ? 'active' : ''}`}
              onClick={() => onSelectTab('alerts')}
            >
              <span>Alerts</span>
              {activeAlertsCount > 0 && (
                <span className="ps-badge-counter">{activeAlertsCount}</span>
              )}
            </button>

            {/* More Dropdown */}
            <div className="ps-nav-more-wrap" ref={moreMenuRef} style={{ position: 'relative' }}>
              <button
                type="button"
                className={`ps-nav-link ${isMoreActive ? 'active' : ''}`}
                onClick={() => setIsMoreMenuOpen(!isMoreMenuOpen)}
                aria-expanded={isMoreMenuOpen}
              >
                <span>More</span>
                <span style={{ fontSize: '10px', marginLeft: '2px' }}>▼</span>
              </button>

              {isMoreMenuOpen && (
                <div
                  className="ps-search-dropdown"
                  style={{
                    position: 'absolute',
                    top: 'calc(100% + 6px)',
                    right: 0,
                    width: '180px',
                    boxShadow: 'var(--shadow-dropdown)',
                  }}
                >
                  <button
                    type="button"
                    className="ps-search-item"
                    onClick={() => {
                      onSelectTab('sensors');
                      setIsMoreMenuOpen(false);
                    }}
                  >
                    <span>📊 Sensors</span>
                  </button>
                  <button
                    type="button"
                    className="ps-search-item"
                    onClick={() => {
                      onSelectTab('history');
                      setIsMoreMenuOpen(false);
                    }}
                  >
                    <span>⏱ History</span>
                  </button>
                  <button
                    type="button"
                    className="ps-search-item"
                    onClick={() => {
                      onSelectTab('status');
                      setIsMoreMenuOpen(false);
                    }}
                  >
                    <span>⚡ System Status</span>
                  </button>
                  <button
                    type="button"
                    className="ps-search-item"
                    onClick={() => {
                      onSelectTab('settings');
                      setIsMoreMenuOpen(false);
                    }}
                  >
                    <span>⚙️ Settings</span>
                  </button>
                </div>
              )}
            </div>
          </nav>

          {/* Topbar Controls */}
          <div className="ps-topbar-controls">
            {/* Connection Indicator */}
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                fontSize: '12px',
                color: 'var(--text-muted)',
              }}
              title={connected ? 'Live FastAPI Backend Connected' : 'Local Demonstration Mode Active'}
            >
              <span
                style={{
                  width: '8px',
                  height: '8px',
                  borderRadius: '50%',
                  backgroundColor: connected ? 'var(--primary-emerald)' : 'var(--risk-watch)',
                  display: 'inline-block',
                }}
              />
              <span className="ps-hide-sm" style={{ fontWeight: 500 }}>
                {connected ? 'Live' : 'Demo'}
              </span>
            </div>

            {/* Theme Toggle */}
            <button
              type="button"
              className="ps-btn-icon"
              onClick={onToggleTheme}
              title={`Switch to ${currentTheme === 'light' ? 'Dark' : 'Light'} Mode`}
              aria-label="Toggle Theme"
            >
              {currentTheme === 'light' ? '🌙' : '☀️'}
            </button>
          </div>
        </div>
      </header>

      {/* Change Location Modal */}
      {isLocationModalOpen && (
        <div className="ps-modal-backdrop" onClick={() => setIsLocationModalOpen(false)}>
          <div className="ps-modal-panel" onClick={(e) => e.stopPropagation()}>
            <div className="ps-modal-header">
              <div>
                <h3 style={{ fontSize: '17px', fontWeight: 700, color: 'var(--text-primary)' }}>
                  Change Monitored Location
                </h3>
                <p style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
                  Current: 📍 {currentLocation.name}, {currentLocation.state}
                </p>
              </div>
              <button
                type="button"
                style={{ color: 'var(--text-muted)', fontSize: '18px', padding: '4px' }}
                onClick={() => setIsLocationModalOpen(false)}
              >
                ✕
              </button>
            </div>

            <div className="ps-modal-body">
              {/* Search box inside modal */}
              <div className="ps-search-input-box" style={{ marginBottom: '16px' }}>
                <span className="ps-search-icon">🔍</span>
                <input
                  type="text"
                  className="ps-search-input"
                  placeholder="Search city, district, or state..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  autoFocus
                />
              </div>

              {/* Autocomplete Results if typing */}
              {searchQuery && searchResults.length > 0 && (
                <div style={{ marginBottom: '20px' }}>
                  <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '8px' }}>
                    SEARCH RESULTS
                  </div>
                  {searchResults.map((r) => (
                    <button
                      key={r.id}
                      type="button"
                      className="ps-search-item"
                      style={{ borderRadius: 'var(--radius-sm)', marginBottom: '4px' }}
                      onClick={() => handleSelectSearchResult(r)}
                    >
                      <div className="ps-search-item-left">
                        <span>📍</span>
                        <div style={{ textAlign: 'left' }}>
                          <div className="ps-search-item-title">{r.label}</div>
                          <div className="ps-search-item-subtitle">{r.sublabel}</div>
                        </div>
                      </div>
                      <span className="ps-trend-pill" style={{ fontSize: '11px' }}>
                        Select →
                      </span>
                    </button>
                  ))}
                </div>
              )}

              {/* Quick Regional Choices */}
              <div style={{ marginBottom: '20px' }}>
                <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '8px' }}>
                  POPULAR MONITORED STATIONS
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '8px' }}>
                  {PRIMARY_MONITORED_LOCATIONS.slice(0, 8).map((loc) => (
                    <button
                      key={loc.id}
                      type="button"
                      className="ps-btn ps-btn-secondary"
                      style={{
                        justifyContent: 'flex-start',
                        padding: '10px 12px',
                        fontSize: '13px',
                        borderColor: loc.id === currentLocation.id ? 'var(--primary-emerald)' : 'var(--border-subtle)',
                        backgroundColor: loc.id === currentLocation.id ? 'var(--primary-emerald-light)' : 'transparent',
                      }}
                      onClick={() => {
                        onChangeLocation(loc);
                        setIsLocationModalOpen(false);
                      }}
                    >
                      <span>📍</span>
                      <span style={{ fontWeight: 600 }}>{loc.name}</span>
                      <span style={{ fontSize: '11px', color: 'var(--text-muted)', marginLeft: 'auto' }}>
                        {loc.stateCode}
                      </span>
                    </button>
                  ))}
                </div>
              </div>

              {/* Return to India Map link */}
              <div style={{ borderTop: '1px solid var(--border-subtle)', paddingTop: '16px', textAlign: 'center' }}>
                <button
                  type="button"
                  className="ps-btn ps-btn-text"
                  onClick={() => {
                    setIsLocationModalOpen(false);
                    onReturnToLanding();
                  }}
                >
                  ← Select on India Map
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Mobile Bottom Navigation */}
      <nav className="ps-mobile-nav" aria-label="Mobile Navigation">
        <button
          type="button"
          className={`ps-mobile-nav-item ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => onSelectTab('overview')}
        >
          <span className="ps-mobile-nav-icon">🏠</span>
          <span>Home</span>
        </button>

        <button
          type="button"
          className={`ps-mobile-nav-item ${activeTab === 'map' ? 'active' : ''}`}
          onClick={() => onSelectTab('map')}
        >
          <span className="ps-mobile-nav-icon">🗺️</span>
          <span>Map</span>
        </button>

        <button
          type="button"
          className={`ps-mobile-nav-item ${activeTab === 'earthwake' ? 'active' : ''}`}
          onClick={() => onSelectTab('earthwake')}
        >
          <span className="ps-mobile-nav-icon">⚡</span>
          <span>Earth Wake</span>
        </button>

        <button
          type="button"
          className={`ps-mobile-nav-item ${activeTab === 'alerts' ? 'active' : ''}`}
          onClick={() => onSelectTab('alerts')}
        >
          <span className="ps-mobile-nav-icon">🔔</span>
          <span>Alerts</span>
          {activeAlertsCount > 0 && (
            <span
              style={{
                position: 'absolute',
                top: '4px',
                right: '10px',
                width: '6px',
                height: '6px',
                borderRadius: '50%',
                backgroundColor: 'var(--risk-warning)',
              }}
            />
          )}
        </button>

        <button
          type="button"
          className={`ps-mobile-nav-item ${isMoreActive ? 'active' : ''}`}
          onClick={() => onSelectTab('sensors')}
        >
          <span className="ps-mobile-nav-icon">⋯</span>
          <span>More</span>
        </button>
      </nav>
    </>
  );
};
