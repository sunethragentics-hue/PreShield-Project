import React, { useState, useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import {
  searchLocations,
  INDIAN_STATES,
  PRIMARY_MONITORED_LOCATIONS,
  type StateGeoInfo,
  type LocationItem,
} from '../../data/indiaLocations';
import { LEVEL_META, normalizeLevel } from '../../utils/simpleStatus';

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
  const [query, setQuery] = useState('');
  const [focused, setFocused] = useState(false);
  const [pickedCity, setPickedCity] = useState<LocationItem | null>(null);

  const mapRef = useRef<HTMLDivElement | null>(null);
  const leafletRef = useRef<L.Map | null>(null);
  const tileRef = useRef<L.TileLayer | null>(null);
  const darkLabelsRef = useRef<L.TileLayer | null>(null);
  const initialThemeRef = useRef(currentTheme);

  const results = query.trim() ? searchLocations(query) : [];

  const handlePickResult = (item: ReturnType<typeof searchLocations>[0]) => {
    setQuery('');
    setFocused(false);
    if (item.type === 'state') {
      const st = INDIAN_STATES.find((s) => s.code === item.stateCode);
      if (st) onSelectState(st);
      return;
    }
    const loc = PRIMARY_MONITORED_LOCATIONS.find((l) => l.id === item.id);
    if (loc) onSelectLocation(loc);
  };

  // Initialize simple India map with color-coded city dots
  useEffect(() => {
    if (!mapRef.current || leafletRef.current) return;

    const map = L.map(mapRef.current, {
      center: [21.5, 79.0],
      zoom: 5,
      minZoom: 4,
      maxZoom: 12,
      scrollWheelZoom: false,
      attributionControl: false,
    });

    const tileUrl =
      initialThemeRef.current === 'dark'
        ? 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}'
        : 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}';

    tileRef.current = L.tileLayer(tileUrl, { maxZoom: 18 }).addTo(map);
    if (initialThemeRef.current === 'dark') {
      darkLabelsRef.current = L.tileLayer(
        'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}',
        { maxZoom: 18 }
      ).addTo(map);
    }

    PRIMARY_MONITORED_LOCATIONS.forEach((loc) => {
      const meta = LEVEL_META[normalizeLevel(loc.risk)];
      const icon = L.divIcon({
        className: 'sui-map-dot-icon',
        html: `<div style="
          width: 18px;
          height: 18px;
          border-radius: 50%;
          background: ${meta.color};
          border: 3px solid #ffffff;
          box-shadow: 0 2px 8px rgba(0,0,0,0.3);
          cursor: pointer;
        "></div>`,
        iconSize: [18, 18],
        iconAnchor: [9, 9],
      });

      const marker = L.marker([loc.latitude, loc.longitude], { icon }).addTo(map);
      marker.bindTooltip(loc.name, { direction: 'top', offset: [0, -10] });
      marker.on('click', () => {
        setPickedCity(loc);
        map.flyTo([loc.latitude, loc.longitude], 7, { duration: 0.6 });
      });
    });

    leafletRef.current = map;

    return () => {
      map.remove();
      leafletRef.current = null;
      tileRef.current = null;
      darkLabelsRef.current = null;
    };
  }, []);

  // Swap map tiles cleanly when theme changes
  useEffect(() => {
    const map = leafletRef.current;
    if (!map || !tileRef.current) return;
    const isDark = currentTheme === 'dark';
    const tileUrl = isDark
      ? 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}'
      : 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}';
    tileRef.current.setUrl(tileUrl);

    if (isDark && !darkLabelsRef.current) {
      darkLabelsRef.current = L.tileLayer(
        'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}',
        { maxZoom: 18 }
      ).addTo(map);
    } else if (!isDark && darkLabelsRef.current) {
      map.removeLayer(darkLabelsRef.current);
      darkLabelsRef.current = null;
    }
  }, [currentTheme]);

  return (
    <div className="sui-shell">
      <header className="sui-header">
        <div className="sui-header-inner">
          <div className="sui-brand">
            <span className="sui-brand-mark">🛡️</span>
            <span>PRE-SHIELD</span>
          </div>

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
      </header>

      <main className="sui-landing">
        <h1 className="sui-landing-title">Check safety in any city</h1>
        <p className="sui-landing-sub">Instant flood, landslide &amp; quake alerts — simple to read.</p>

        {/* Simple Search Bar */}
        <div className="sui-search-wrap">
          <div className="sui-search-box">
            <span>🔍</span>
            <input
              type="text"
              className="sui-search-input"
              placeholder="Search city or state..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onFocus={() => setFocused(true)}
              onBlur={() => setTimeout(() => setFocused(false), 200)}
              aria-label="Search city or state"
            />
            {query && (
              <button
                type="button"
                style={{ background: 'none', border: 'none', color: 'var(--sui-text-muted)', cursor: 'pointer', fontSize: 15 }}
                onClick={() => setQuery('')}
              >
                ✕
              </button>
            )}
          </div>

          {focused && results.length > 0 && (
            <div className="sui-search-menu">
              {results.slice(0, 8).map((item) => {
                const meta = LEVEL_META[normalizeLevel(item.risk)];
                return (
                  <button
                    key={item.id}
                    type="button"
                    className="sui-search-option"
                    onMouseDown={() => handlePickResult(item)}
                  >
                    <div>
                      <div style={{ fontWeight: 600 }}>{item.label}</div>
                      <div style={{ fontSize: 12, color: 'var(--sui-text-muted)' }}>{item.sublabel}</div>
                    </div>
                    <span className={`sui-pill ${meta.level}`}>{meta.shortLabel}</span>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* One-Click Popular Cities */}
        <div className="sui-city-grid">
          {PRIMARY_MONITORED_LOCATIONS.slice(0, 8).map((loc) => {
            const meta = LEVEL_META[normalizeLevel(loc.risk)];
            return (
              <button
                key={loc.id}
                type="button"
                className="sui-city-card"
                onClick={() => onSelectLocation(loc)}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
                  <span className="sui-city-card-name">{loc.name}</span>
                  <span className={`sui-pill ${meta.level}`} style={{ fontSize: 11 }}>{meta.shortLabel}</span>
                </div>
                <span className="sui-city-card-state">{loc.state}</span>
              </button>
            );
          })}
        </div>

        {/* Clean Interactive Map */}
        <div className="sui-map-card">
          <div ref={mapRef} className="sui-map-canvas" style={{ height: 400 }} />

          {pickedCity && (
            <div className="sui-map-overlay-card">
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
                <strong style={{ fontSize: 16 }}>{pickedCity.name}</strong>
                <span className={`sui-pill ${normalizeLevel(pickedCity.risk)}`}>
                  {LEVEL_META[normalizeLevel(pickedCity.risk)].shortLabel}
                </span>
              </div>
              <div style={{ fontSize: 13, color: 'var(--sui-text-soft)', marginBottom: 12 }}>
                {pickedCity.state}
              </div>
              <button
                type="button"
                className="sui-btn sui-btn-primary"
                style={{ width: '100%' }}
                onClick={() => onSelectLocation(pickedCity)}
              >
                Open {pickedCity.name} →
              </button>
            </div>
          )}
        </div>
      </main>

      <footer className="sui-footer">
        PRE-SHIELD • Simple early safety alerts
      </footer>
    </div>
  );
};
