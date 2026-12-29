import React, { useState } from 'react';
import { INDIAN_STATES, type StateGeoInfo } from '../../data/indiaLocations';

export interface IndiaInteractiveMapProps {
  selectedStateCode?: string;
  onSelectState: (state: StateGeoInfo) => void;
  onOpenStateOverview: (state: StateGeoInfo, cityId?: string) => void;
}

// Map geographical positions (normalized to SVG grid: 0-650 x 0-720)
// Coordinates aligned with India's geographical projection
interface StateMapCoords {
  code: string;
  x: number;
  y: number;
  width: number;
  height: number;
  rx?: number;
  shape?: string; // SVG path data
}

const STATE_COORDINATES: Record<string, StateMapCoords> = {
  // Northern Region
  LA: { code: 'LA', x: 230, y: 35, width: 95, height: 60, rx: 12 },
  JK: { code: 'JK', x: 175, y: 48, width: 60, height: 62, rx: 10 },
  HP: { code: 'HP', x: 220, y: 105, width: 55, height: 42, rx: 8 },
  PB: { code: 'PB', x: 175, y: 118, width: 48, height: 44, rx: 8 },
  UK: { code: 'UK', x: 270, y: 122, width: 50, height: 42, rx: 8 },
  HR: { code: 'HR', x: 200, y: 156, width: 44, height: 42, rx: 7 },
  DL: { code: 'DL', x: 226, y: 172, width: 22, height: 20, rx: 5 },
  CH: { code: 'CH', x: 215, y: 125, width: 16, height: 16, rx: 4 },

  // Western Region
  RJ: { code: 'RJ', x: 120, y: 180, width: 105, height: 95, rx: 14 },
  GJ: { code: 'GJ', x: 75, y: 282, width: 100, height: 82, rx: 14 },
  DN: { code: 'DN', x: 140, y: 366, width: 22, height: 18, rx: 4 },
  GA: { code: 'GA', x: 165, y: 520, width: 26, height: 22, rx: 6 },

  // Central Region
  MP: { code: 'MP', x: 220, y: 268, width: 125, height: 90, rx: 14 },
  CG: { code: 'CG', x: 340, y: 335, width: 65, height: 95, rx: 12 },

  // Northern-Central / Gangetic Plains
  UP: { code: 'UP', x: 250, y: 182, width: 125, height: 82, rx: 12 },
  BR: { code: 'BR', x: 380, y: 235, width: 85, height: 58, rx: 10 },
  JH: { code: 'JH', x: 385, y: 298, width: 72, height: 60, rx: 10 },

  // Eastern Region
  WB: { code: 'WB', x: 445, y: 275, width: 55, height: 98, rx: 10 },
  OD: { code: 'OD', x: 375, y: 378, width: 85, height: 75, rx: 12 },
  SK: { code: 'SK', x: 448, y: 205, width: 28, height: 26, rx: 6 },

  // North-Eastern Region
  AS: { code: 'AS', x: 508, y: 222, width: 75, height: 46, rx: 8 },
  AR: { code: 'AR', x: 535, y: 168, width: 85, height: 52, rx: 10 },
  ML: { code: 'ML', x: 498, y: 265, width: 45, height: 24, rx: 6 },
  NL: { code: 'NL', x: 578, y: 226, width: 34, height: 32, rx: 6 },
  MN: { code: 'MN', x: 570, y: 260, width: 34, height: 32, rx: 6 },
  MZ: { code: 'MZ', x: 546, y: 294, width: 32, height: 38, rx: 6 },
  TR: { code: 'TR', x: 520, y: 296, width: 28, height: 30, rx: 6 },

  // Western & Southern Region
  MH: { code: 'MH', x: 175, y: 362, width: 130, height: 98, rx: 14 },
  TS: { code: 'TS', x: 260, y: 442, width: 78, height: 70, rx: 12 },
  AP: { code: 'AP', x: 280, y: 495, width: 90, height: 95, rx: 12 },
  KA: { code: 'KA', x: 185, y: 472, width: 88, height: 110, rx: 14 }, // Karnataka prominently highlighted
  KL: { code: 'KL', x: 195, y: 585, width: 45, height: 85, rx: 10 },
  TN: { code: 'TN', x: 238, y: 578, width: 80, height: 95, rx: 14 },
  PY: { code: 'PY', x: 305, y: 615, width: 20, height: 20, rx: 5 },

  // Island Territories
  LD: { code: 'LD', x: 135, y: 620, width: 35, height: 45, rx: 8 },
  AN: { code: 'AN', x: 545, y: 550, width: 35, height: 85, rx: 8 },
};

export const IndiaInteractiveMap: React.FC<IndiaInteractiveMapProps> = ({
  selectedStateCode = 'KA',
  onSelectState,
  onOpenStateOverview,
}) => {
  const [hoveredState, setHoveredState] = useState<StateGeoInfo | null>(null);
  const [activeRegionFilter, setActiveRegionFilter] = useState<string>('All');

  const selectedState = INDIAN_STATES.find((s) => s.code === selectedStateCode) || INDIAN_STATES.find((s) => s.code === 'KA')!;

  const getRiskColor = (risk: string) => {
    switch (risk) {
      case 'CRITICAL': return '#ef4444';
      case 'WARNING': return '#f97316';
      case 'WATCH': return '#f59e0b';
      case 'SAFE':
      default: return '#10b981';
    }
  };

  return (
    <div className="ps-india-map-card">
      {/* Region Filter Bar */}
      <div className="ps-quick-pills" style={{ marginBottom: '14px' }}>
        {['All', 'South', 'North', 'West', 'East', 'Central', 'Northeast'].map((region) => (
          <button
            key={region}
            type="button"
            className={`ps-quick-pill ${activeRegionFilter === region ? 'active' : ''}`}
            style={activeRegionFilter === region ? { backgroundColor: 'var(--primary-emerald)', color: '#fff', borderColor: 'var(--primary-emerald)' } : {}}
            onClick={() => setActiveRegionFilter(region)}
          >
            {region}
          </button>
        ))}
      </div>

      <div className="ps-map-instructions">
        <span>Click any state on the map to inspect risk and open monitoring overview</span>
      </div>

      {/* Interactive Map Visual */}
      <div className="ps-map-svg-wrap">
        <svg
          viewBox="0 0 650 710"
          className="ps-india-svg"
          style={{ width: '100%', height: 'auto', display: 'block' }}
        >
          <defs>
            <filter id="mapShadow" x="-10%" y="-10%" width="120%" height="120%">
              <feDropShadow dx="0" dy="3" stdDeviation="4" floodOpacity="0.08" floodColor="#172016" />
            </filter>
            <radialGradient id="oceanGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="var(--primary-emerald)" stopOpacity="0.04" />
              <stop offset="100%" stopColor="transparent" stopOpacity="0" />
            </radialGradient>
          </defs>

          {/* Subtle geographical background boundary */}
          <rect x="10" y="10" width="630" height="690" rx="20" fill="url(#oceanGlow)" />

          {/* India Boundary silhouette backing */}
          <path
            d="M 230 35 L 325 40 L 330 90 L 320 120 L 370 170 L 440 190 L 530 160 L 610 180 L 620 220 L 580 250 L 580 320 L 540 330 L 490 320 L 450 370 L 380 430 L 320 590 L 260 670 L 220 670 L 190 580 L 170 480 L 160 380 L 70 340 L 70 280 L 130 190 L 170 110 Z"
            fill="var(--bg-card-subtle)"
            stroke="var(--border-subtle)"
            strokeWidth="1.5"
            strokeDasharray="4 4"
            opacity="0.4"
          />

          {/* States & UTs Nodes */}
          {INDIAN_STATES.map((st) => {
            const coords = STATE_COORDINATES[st.code];
            if (!coords) return null;

            const isSelected = selectedState.code === st.code;
            const isHovered = hoveredState?.code === st.code;
            const isFilteredIn = activeRegionFilter === 'All' || st.region === activeRegionFilter;

            return (
              <g
                key={st.code}
                className="ps-map-state-group"
                style={{ cursor: 'pointer', opacity: isFilteredIn ? 1 : 0.25, transition: 'all 0.2s ease' }}
                onMouseEnter={() => setHoveredState(st)}
                onMouseLeave={() => setHoveredState(null)}
                onClick={() => onSelectState(st)}
              >
                {/* State Territory Block */}
                <rect
                  x={coords.x}
                  y={coords.y}
                  width={coords.width}
                  height={coords.height}
                  rx={coords.rx || 8}
                  fill={isSelected ? 'var(--primary-emerald)' : isHovered ? 'var(--accent-lime)' : 'var(--bg-card)'}
                  stroke={isSelected ? '#ffffff' : isHovered ? 'var(--primary-emerald)' : 'var(--border-card)'}
                  strokeWidth={isSelected ? 2.5 : isHovered ? 2 : 1.2}
                  style={{
                    filter: isSelected ? 'drop-shadow(0 4px 10px rgba(16, 185, 129, 0.45))' : 'none',
                    transition: 'all 0.15s ease',
                  }}
                />

                {/* State Risk Indicator Dot */}
                <circle
                  cx={coords.x + coords.width - 9}
                  cy={coords.y + 9}
                  r="3.5"
                  fill={getRiskColor(st.risk)}
                />

                {/* State Code Label */}
                <text
                  x={coords.x + coords.width / 2}
                  y={coords.y + coords.height / 2 + 1}
                  textAnchor="middle"
                  dominantBaseline="middle"
                  fill={isSelected ? '#ffffff' : isHovered ? '#111713' : 'var(--text-primary)'}
                  fontSize={coords.width < 35 ? '10' : '12'}
                  fontWeight={isSelected || isHovered ? '700' : '600'}
                  fontFamily="var(--font-sans)"
                  pointerEvents="none"
                >
                  {st.code}
                </text>

                {/* State Name Label (if space permits) */}
                {coords.height >= 40 && coords.width >= 55 && (
                  <text
                    x={coords.x + coords.width / 2}
                    y={coords.y + coords.height / 2 + 14}
                    textAnchor="middle"
                    dominantBaseline="middle"
                    fill={isSelected ? 'rgba(255,255,255,0.85)' : 'var(--text-muted)'}
                    fontSize="8.5"
                    fontWeight="500"
                    fontFamily="var(--font-sans)"
                    pointerEvents="none"
                  >
                    {st.name.length > 10 ? st.name.slice(0, 9) + '…' : st.name}
                  </text>
                )}
              </g>
            );
          })}

          {/* Hover Tooltip Overlay */}
          {hoveredState && STATE_COORDINATES[hoveredState.code] && (
            <g
              transform={`translate(${STATE_COORDINATES[hoveredState.code].x + STATE_COORDINATES[hoveredState.code].width / 2}, ${Math.max(25, STATE_COORDINATES[hoveredState.code].y - 30)})`}
              pointerEvents="none"
              style={{ transition: 'all 0.1s ease' }}
            >
              <rect
                x="-75"
                y="-15"
                width="150"
                height="30"
                rx="6"
                fill="var(--text-primary)"
                opacity="0.95"
              />
              <text
                x="0"
                y="4"
                textAnchor="middle"
                fill="var(--bg-card)"
                fontSize="11.5"
                fontWeight="600"
                fontFamily="var(--font-sans)"
              >
                {hoveredState.name} • {hoveredState.risk}
              </text>
            </g>
          )}
        </svg>
      </div>

      {/* Selected State Action Card */}
      {selectedState && (
        <div className="ps-selected-state-banner">
          <div style={{ textAlign: 'left' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '16px', fontWeight: 700, color: 'var(--text-primary)' }}>
                📍 {selectedState.name}
              </span>
              <span
                className="ps-trend-pill"
                style={{
                  backgroundColor: selectedState.risk === 'SAFE' ? 'var(--risk-safe-bg)' : 'var(--risk-watch-bg)',
                  color: selectedState.risk === 'SAFE' ? 'var(--risk-safe-text)' : 'var(--risk-watch-text)',
                  fontSize: '11px',
                }}
              >
                {selectedState.risk === 'SAFE' ? '🟢 Safe' : selectedState.risk === 'WATCH' ? '🟡 Watch' : '🟠 Warning'}
              </span>
            </div>
            <div style={{ fontSize: '12.5px', color: 'var(--text-secondary)', marginTop: '3px' }}>
              Capital: {selectedState.capital} • {selectedState.districtsCount} Districts Monitored
            </div>

            {/* Quick Key Districts */}
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '8px' }}>
              {selectedState.keyDistricts.slice(0, 4).map((dist) => (
                <button
                  key={dist}
                  type="button"
                  className="ps-quick-pill"
                  style={{ fontSize: '11.5px', padding: '3px 8px' }}
                  onClick={() => onOpenStateOverview(selectedState, dist)}
                >
                  {dist}
                </button>
              ))}
            </div>
          </div>

          <button
            type="button"
            className="ps-btn ps-btn-primary"
            style={{ padding: '10px 18px', whiteSpace: 'nowrap' }}
            onClick={() => onOpenStateOverview(selectedState)}
          >
            Open Overview →
          </button>
        </div>
      )}
    </div>
  );
};
