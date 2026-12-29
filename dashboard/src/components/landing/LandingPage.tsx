import React, { useState } from 'react';
import { India3DMap } from './India3DMap';
import {
  searchLocations,
  INDIAN_STATES,
  PRIMARY_MONITORED_LOCATIONS,
  type StateGeoInfo,
  type LocationItem,
} from '../../data/indiaLocations';

export interface LandingPageProps {
  onSelectLocation: (loc: LocationItem) => void;
  onSelectState: (state: StateGeoInfo) => void;
  currentTheme: 'light' | 'dark';
  onToggleTheme: () => void;
}

export const LandingPage: React.FC<LandingPageProps> = ({
  onSelectLocation,
  onSelectState,
  currentTheme,
  onToggleTheme,
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedStateCode, setSelectedStateCode] = useState('KA'); // Default Karnataka
  const [isSearchFocused, setIsSearchFocused] = useState(false);

  const searchResults = searchQuery ? searchLocations(searchQuery) : [];

  const handleSelectSearchResult = (result: ReturnType<typeof searchLocations>[0]) => {
    setSearchQuery('');
    setIsSearchFocused(false);

    if (result.type === 'state') {
      const stateObj = INDIAN_STATES.find((s) => s.code === result.stateCode);
      if (stateObj) {
        setSelectedStateCode(stateObj.code);
        onSelectState(stateObj);
      }
    } else {
      const locObj = PRIMARY_MONITORED_LOCATIONS.find((l) => l.id === result.id);
      if (locObj) {
        setSelectedStateCode(locObj.stateCode);
        onSelectLocation(locObj);
      }
    }
  };

  const handleMapSelectState = (state: StateGeoInfo) => {
    setSelectedStateCode(state.code);
  };

  const handleMapOpenOverview = (state: StateGeoInfo, districtName?: string) => {
    if (districtName) {
      // Find if district matches a monitored location
      const matchedLoc = PRIMARY_MONITORED_LOCATIONS.find(
        (l) => l.name.toLowerCase() === districtName.toLowerCase() || l.district?.toLowerCase() === districtName.toLowerCase()
      );
      if (matchedLoc) {
        onSelectLocation(matchedLoc);
        return;
      }
    }
    onSelectState(state);
  };

  return (
    <div className="ps-app">
      {/* Minimal Top Brand Bar */}
      <header className="ps-topbar">
        <div className="ps-topbar-inner">
          <div className="ps-brand">
            <div className="ps-brand-badge">🛡️</div>
            <span className="ps-brand-title">PRE-SHIELD</span>
          </div>

          <div className="ps-topbar-controls">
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

      {/* Main Landing Area */}
      <main className="ps-landing-wrapper">
        <div className="ps-landing-tagline">PREDICT • PREPARE • PROTECT</div>
        <h1 className="ps-landing-title">Where do you want to check?</h1>
        <p className="ps-landing-subtitle">
          Select any region or search by state, district, or city to view real-time risk status.
        </p>

        {/* Clean Search Interface */}
        <div className="ps-search-container">
          <div className="ps-search-input-box">
            <span className="ps-search-icon">🔍</span>
            <input
              type="text"
              className="ps-search-input"
              placeholder="Search state, district or city..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onFocus={() => setIsSearchFocused(true)}
              onBlur={() => setTimeout(() => setIsSearchFocused(false), 250)}
              aria-label="Search location"
            />
            {searchQuery && (
              <button
                type="button"
                style={{ color: 'var(--text-muted)', fontSize: '14px', padding: '0 4px' }}
                onClick={() => setSearchQuery('')}
              >
                ✕
              </button>
            )}
          </div>

          {/* Minimal Autocomplete Dropdown */}
          {isSearchFocused && searchResults.length > 0 && (
            <div className="ps-search-dropdown">
              {searchResults.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className="ps-search-item"
                  onMouseDown={() => handleSelectSearchResult(item)}
                >
                  <div className="ps-search-item-left">
                    <span style={{ fontSize: '16px' }}>📍</span>
                    <div>
                      <div className="ps-search-item-title">{item.label}</div>
                      <div className="ps-search-item-subtitle">{item.sublabel}</div>
                    </div>
                  </div>
                  <span
                    className="ps-trend-pill"
                    style={{
                      backgroundColor: item.risk === 'SAFE' ? 'var(--risk-safe-bg)' : 'var(--risk-watch-bg)',
                      color: item.risk === 'SAFE' ? 'var(--risk-safe-text)' : 'var(--risk-watch-text)',
                      fontSize: '11px',
                    }}
                  >
                    {item.risk === 'SAFE' ? '🟢 Safe' : '🟡 Watch'}
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Interactive 3D India Map & District Explorer */}
        <India3DMap
          selectedStateCode={selectedStateCode}
          onSelectState={handleMapSelectState}
          onSelectDistrict={onSelectLocation}
          onOpenStateOverview={handleMapOpenOverview}
        />
      </main>

      {/* Clean Footer */}
      <footer className="ps-footer">
        <div className="ps-footer-inner">
          <div>
            <strong>PRE-SHIELD</strong> • Early environmental hazard & risk monitoring
          </div>
          <div>Simple on the surface, powerful underneath.</div>
        </div>
      </footer>
    </div>
  );
};
