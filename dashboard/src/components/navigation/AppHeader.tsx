import React, { useState } from 'react';
import type { LocationItem } from '../../data/indiaLocations';
import { searchLocations, PRIMARY_MONITORED_LOCATIONS } from '../../data/indiaLocations';
import { LEVEL_META, normalizeLevel } from '../../utils/simpleStatus';

export type MainTabType = 'overview' | 'map' | 'model3d' | 'earthwake' | 'alerts' | 'sensors' | 'history' | 'status' | 'settings';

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
  const [cityPickerOpen, setCityPickerOpen] = useState(false);
  const [query, setQuery] = useState('');

  const results = query.trim() ? searchLocations(query) : [];

  const pickSearchResult = (result: ReturnType<typeof searchLocations>[0]) => {
    const exact = PRIMARY_MONITORED_LOCATIONS.find((l) => l.id === result.id);
    const fallback = PRIMARY_MONITORED_LOCATIONS.find((l) => l.stateCode === result.stateCode) || PRIMARY_MONITORED_LOCATIONS[0];
    onChangeLocation(exact || fallback);
    setCityPickerOpen(false);
    setQuery('');
  };

  const navItems: { id: MainTabType; label: string; icon: string; badge?: number }[] = [
    { id: 'overview', label: 'Home', icon: '🏠' },
    { id: 'map', label: 'Map', icon: '🗺️' },
    { id: 'model3d', label: '3D Model', icon: '🧊' },
    { id: 'alerts', label: 'Alerts', icon: '🔔', badge: activeAlertsCount },
  ];

  const isActive = (id: MainTabType) => {
    if (id === 'overview') return activeTab === 'overview' || activeTab === 'sensors' || activeTab === 'earthwake';
    if (id === 'alerts') return activeTab === 'alerts' || activeTab === 'history';
    return activeTab === id;
  };

  return (
    <>
      <header className="sui-header">
        <div className="sui-header-inner">
          {/* Brand + City Switcher */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, minWidth: 0 }}>
            <button
              type="button"
              className="sui-brand"
              onClick={onReturnToLanding}
              title="All cities"
            >
              <span className="sui-brand-mark">🛡️</span>
              <span className="sui-hide-mobile">PRE-SHIELD</span>
            </button>

            <button
              type="button"
              className="sui-city-btn"
              onClick={() => setCityPickerOpen(true)}
            >
              <span>📍</span>
              <span>{currentLocation.name}</span>
              <span style={{ fontSize: 10, opacity: 0.6 }}>▼</span>
            </button>
          </div>

          {/* Simple 3-Tab Navigation */}
          <nav className="sui-nav" aria-label="Main Navigation">
            {navItems.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`sui-nav-btn ${isActive(item.id) ? 'active' : ''}`}
                onClick={() => onSelectTab(item.id)}
              >
                <span>{item.label}</span>
                {item.badge !== undefined && item.badge > 0 && (
                  <span className="sui-nav-count">{item.badge}</span>
                )}
              </button>
            ))}
          </nav>

          {/* Minimal Right Controls */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span
              className="sui-hide-mobile"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: 6,
                fontSize: 12.5,
                fontWeight: 600,
                color: 'var(--sui-text-muted)',
              }}
              title={connected ? 'Live data connected' : 'Demo mode'}
            >
              <span className={`sui-status-dot ${connected ? 'live' : 'demo'}`} />
              <span>{connected ? 'Live' : 'Demo'}</span>
            </span>

            <button
              type="button"
              className="sui-icon-btn"
              onClick={onToggleTheme}
              aria-label="Toggle theme"
              title={currentTheme === 'light' ? 'Dark mode' : 'Light mode'}
            >
              {currentTheme === 'light' ? '🌙' : '☀️'}
            </button>
          </div>
        </div>
      </header>

      {/* City Picker Modal */}
      {cityPickerOpen && (
        <div className="sui-backdrop" onClick={() => setCityPickerOpen(false)}>
          <div className="sui-modal" onClick={(e) => e.stopPropagation()}>
            <div className="sui-modal-head">
              <strong style={{ fontSize: 18 }}>Pick a city</strong>
              <button
                type="button"
                className="sui-icon-btn"
                onClick={() => setCityPickerOpen(false)}
                aria-label="Close"
              >
                ✕
              </button>
            </div>

            <div className="sui-modal-body">
              <div className="sui-search-box" style={{ boxShadow: 'none' }}>
                <span>🔍</span>
                <input
                  type="text"
                  className="sui-search-input"
                  placeholder="Search city or state..."
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  autoFocus
                />
                {query && (
                  <button
                    type="button"
                    style={{ background: 'none', border: 'none', color: 'var(--sui-text-muted)', cursor: 'pointer' }}
                    onClick={() => setQuery('')}
                  >
                    ✕
                  </button>
                )}
              </div>

              {query.trim() ? (
                <div style={{ display: 'flex', flexDirection: 'column', border: '1px solid var(--sui-border)', borderRadius: 'var(--sui-radius-md)', overflow: 'hidden' }}>
                  {results.length === 0 ? (
                    <div style={{ padding: 18, textAlign: 'center', fontSize: 14, color: 'var(--sui-text-muted)' }}>
                      No city found
                    </div>
                  ) : (
                    results.slice(0, 8).map((r) => {
                      const meta = LEVEL_META[normalizeLevel(r.risk)];
                      return (
                        <button
                          key={r.id}
                          type="button"
                          className="sui-search-option"
                          onClick={() => pickSearchResult(r)}
                        >
                          <div>
                            <div style={{ fontWeight: 600 }}>{r.label}</div>
                            <div style={{ fontSize: 12, color: 'var(--sui-text-muted)' }}>{r.sublabel}</div>
                          </div>
                          <span className={`sui-pill ${meta.level}`}>{meta.shortLabel}</span>
                        </button>
                      );
                    })
                  )}
                </div>
              ) : (
                <div className="sui-city-grid" style={{ gridTemplateColumns: 'repeat(2, 1fr)', marginBottom: 0 }}>
                  {PRIMARY_MONITORED_LOCATIONS.slice(0, 8).map((loc) => {
                    const meta = LEVEL_META[normalizeLevel(loc.risk)];
                    const selected = loc.id === currentLocation.id;
                    return (
                      <button
                        key={loc.id}
                        type="button"
                        className="sui-city-card"
                        style={selected ? { borderColor: 'var(--sui-accent)', background: 'var(--sui-accent-soft)' } : undefined}
                        onClick={() => {
                          onChangeLocation(loc);
                          setCityPickerOpen(false);
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 6 }}>
                          <span className="sui-city-card-name">{loc.name}</span>
                          <span className={`sui-pill ${meta.level}`} style={{ fontSize: 11 }}>{meta.shortLabel}</span>
                        </div>
                        <span className="sui-city-card-state">{loc.state}</span>
                      </button>
                    );
                  })}
                </div>
              )}

              <button
                type="button"
                className="sui-btn sui-btn-soft"
                onClick={() => {
                  setCityPickerOpen(false);
                  onReturnToLanding();
                }}
              >
                ← View all cities on map
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Mobile Bottom Nav */}
      <nav className="sui-bottom-nav" aria-label="Mobile Navigation">
        {navItems.map((item) => (
          <button
            key={item.id}
            type="button"
            className={`sui-bottom-btn ${isActive(item.id) ? 'active' : ''}`}
            onClick={() => onSelectTab(item.id)}
          >
            <span style={{ fontSize: 20 }}>{item.icon}</span>
            <span>{item.label}</span>
            {item.badge !== undefined && item.badge > 0 && (
              <span
                style={{
                  position: 'absolute',
                  top: 4,
                  right: '26%',
                  width: 8,
                  height: 8,
                  borderRadius: '50%',
                  background: 'var(--sui-critical)',
                }}
              />
            )}
          </button>
        ))}
      </nav>
    </>
  );
};
