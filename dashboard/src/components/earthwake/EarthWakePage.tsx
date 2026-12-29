import React, { useState } from 'react';
import type { LocationItem } from '../../data/indiaLocations';
import type { MonitoredLocation } from '../../types/dashboard';

export interface EarthWakePageProps {
  locationItem: LocationItem;
  monitoredLocation?: MonitoredLocation | null;
  onChangeLocationClick: () => void;
}

interface SeismicZone {
  id: string;
  name: string;
  activityLevel: 'Normal' | 'Watch' | 'Moderate' | 'Critical';
  severity: 'SAFE' | 'WATCH' | 'WARNING' | 'CRITICAL';
  distance: string;
  detectedTime: string;
  acceleration: number;
  vibration: number;
  displacement: number;
  summary: string;
}

export const EarthWakePage: React.FC<EarthWakePageProps> = ({
  locationItem,
  monitoredLocation,
  onChangeLocationClick,
}) => {
  const [selectedZoneId, setSelectedZoneId] = useState<string>('zone-central');
  const [showFullDetails, setShowFullDetails] = useState<boolean>(false);
  const [showAdvancedDetails, setShowAdvancedDetails] = useState<boolean>(false);

  // Derive Earth Wake status from location or props
  const baseRisk = monitoredLocation?.severity || locationItem.risk || 'SAFE';

  const isWarning = baseRisk === 'WARNING' || baseRisk === 'CRITICAL';
  const isWatch = baseRisk === 'WATCH';

  const overallStatus = isWarning ? 'WARNING' : isWatch ? 'WATCH' : 'SAFE';
  const statusLabel = isWarning ? '🟠 MODERATE ACTIVITY' : isWatch ? '🟡 MINOR ACTIVITY' : '🟢 NORMAL';
  const statusSummary = isWarning
    ? `Activity detected near ${locationItem.name}.`
    : isWatch
    ? `Minor ground vibrations detected near ${locationItem.name}.`
    : 'No significant activity detected.';

  // Local Seismic Zones around the selected location
  const zones: SeismicZone[] = [
    {
      id: 'zone-central',
      name: `${locationItem.name} Bedrock Basin`,
      activityLevel: isWarning ? 'Moderate' : isWatch ? 'Watch' : 'Normal',
      severity: overallStatus,
      distance: 'Central Grid (0 km)',
      detectedTime: '4 mins ago',
      acceleration: isWarning ? 0.08 : isWatch ? 0.04 : 0.02,
      vibration: isWarning ? 0.65 : isWatch ? 0.35 : 0.15,
      displacement: isWarning ? 0.06 : 0.01,
      summary: isWarning
        ? `Seismic telemetry indicates moderate vibrational acceleration near ${locationItem.name}.`
        : 'Subsurface bedrock stable. No anomalous micro-tremors registered.',
    },
    {
      id: 'zone-north',
      name: `${locationItem.name} North Ridge`,
      activityLevel: isWatch ? 'Watch' : 'Normal',
      severity: isWatch ? 'WATCH' : 'SAFE',
      distance: '18 km North',
      detectedTime: '12 mins ago',
      acceleration: 0.02,
      vibration: 0.18,
      displacement: 0.01,
      summary: 'Highland slope sensors operating within standard geological baseline.',
    },
    {
      id: 'zone-west',
      name: 'Western Ghats Fault Transition',
      activityLevel: 'Normal',
      severity: 'SAFE',
      distance: '34 km West',
      detectedTime: '22 mins ago',
      acceleration: 0.01,
      vibration: 0.12,
      displacement: 0.01,
      summary: 'Nominal tectonic baseline. Zero crustal deformation detected.',
    },
  ];

  const activeZone = zones.find((z) => z.id === selectedZoneId) || zones[0];

  return (
    <div className="ps-main-container">
      {/* 1. Header with Location and Title */}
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
            EARTH WAKE HAZARD RADAR
          </div>
          <h1 style={{ fontSize: '24px', fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
            Earth Wake
          </h1>
        </div>

        <button
          type="button"
          className="ps-location-pill"
          onClick={onChangeLocationClick}
        >
          <span className="ps-location-icon">📍</span>
          <span>{locationItem.name}, {locationItem.state}</span>
          <span className="ps-chevron">▼</span>
        </button>
      </div>

      {/* 2. Hero Answer Banner: What is happening? How serious? */}
      <div className={`ps-risk-hero ${overallStatus.toLowerCase()}`}>
        <div className="ps-risk-top">
          <div className="ps-risk-badge-group">
            <span className={`ps-risk-dot ${overallStatus.toLowerCase()}`} />
            <div>
              <div className="ps-risk-label">{statusLabel}</div>
              <div className="ps-risk-subtext">{statusSummary}</div>
            </div>
          </div>

          <div
            className="ps-trend-pill"
            style={{
              backgroundColor: 'var(--bg-card)',
              color: 'var(--text-primary)',
              padding: '6px 12px',
              fontSize: '13px',
            }}
          >
            📍 {locationItem.name} Seismic Grid
          </div>
        </div>
      </div>

      {/* 3. Earth Wake Visual Radar Map */}
      <div className="ps-card" style={{ marginBottom: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px' }}>
          <div>
            <h2 style={{ fontSize: '16px', fontWeight: 700, color: 'var(--text-primary)' }}>
              Subsurface Activity Radar
            </h2>
            <p style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
              Click any monitoring zone to view activity readings
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            {zones.map((z) => (
              <button
                key={z.id}
                type="button"
                className={`ps-quick-pill ${selectedZoneId === z.id ? 'active' : ''}`}
                style={selectedZoneId === z.id ? { backgroundColor: 'var(--primary-emerald)', color: '#fff' } : {}}
                onClick={() => setSelectedZoneId(z.id)}
              >
                {z.name.split(' ')[0]}
              </button>
            ))}
          </div>
        </div>

        {/* Clean Interactive SVG Radar Visualization */}
        <div
          style={{
            position: 'relative',
            width: '100%',
            height: '320px',
            borderRadius: 'var(--radius-lg)',
            backgroundColor: 'var(--bg-card-subtle)',
            overflow: 'hidden',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            border: '1px solid var(--border-subtle)',
          }}
        >
          <svg viewBox="0 0 500 320" style={{ width: '100%', height: '100%' }}>
            <defs>
              <radialGradient id="radarPulse" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stopColor="var(--primary-emerald)" stopOpacity="0.15" />
                <stop offset="100%" stopColor="transparent" stopOpacity="0" />
              </radialGradient>
            </defs>

            {/* Concentric Geological Seismic Rings */}
            <circle cx="250" cy="160" r="130" fill="none" stroke="var(--border-subtle)" strokeWidth="1" strokeDasharray="4 4" />
            <circle cx="250" cy="160" r="90" fill="none" stroke="var(--border-subtle)" strokeWidth="1" />
            <circle cx="250" cy="160" r="50" fill="url(#radarPulse)" stroke="var(--border-card)" strokeWidth="1.5" />

            {/* Radar Crosshairs */}
            <line x1="250" y1="20" x2="250" y2="300" stroke="var(--border-subtle)" strokeWidth="0.8" opacity="0.6" />
            <line x1="100" y1="160" x2="400" y2="160" stroke="var(--border-subtle)" strokeWidth="0.8" opacity="0.6" />

            {/* Interactive Zone Hotspots */}
            {/* Zone 1: Central */}
            <g
              style={{ cursor: 'pointer' }}
              onClick={() => setSelectedZoneId('zone-central')}
            >
              <circle
                cx="250"
                cy="160"
                r={isWarning ? 18 : 12}
                fill={isWarning ? 'var(--risk-warning)' : 'var(--primary-emerald)'}
                opacity={selectedZoneId === 'zone-central' ? 1 : 0.8}
                style={{
                  filter: selectedZoneId === 'zone-central' ? 'drop-shadow(0 0 8px rgba(16, 185, 129, 0.6))' : 'none',
                  transition: 'all 0.2s ease',
                }}
              />
              <text x="250" y="195" textAnchor="middle" fontSize="12" fontWeight="700" fill="var(--text-primary)">
                {locationItem.name}
              </text>
            </g>

            {/* Zone 2: North */}
            <g
              style={{ cursor: 'pointer' }}
              onClick={() => setSelectedZoneId('zone-north')}
            >
              <circle
                cx="260"
                cy="90"
                r="10"
                fill="var(--primary-emerald)"
                opacity={selectedZoneId === 'zone-north' ? 1 : 0.65}
              />
              <text x="260" y="75" textAnchor="middle" fontSize="11" fontWeight="600" fill="var(--text-secondary)">
                North Ridge
              </text>
            </g>

            {/* Zone 3: West */}
            <g
              style={{ cursor: 'pointer' }}
              onClick={() => setSelectedZoneId('zone-west')}
            >
              <circle
                cx="160"
                cy="170"
                r="10"
                fill="var(--primary-emerald)"
                opacity={selectedZoneId === 'zone-west' ? 1 : 0.65}
              />
              <text x="160" y="195" textAnchor="middle" fontSize="11" fontWeight="600" fill="var(--text-secondary)">
                West Fault
              </text>
            </g>
          </svg>

          {/* Quick Info Overlay pill */}
          <div
            style={{
              position: 'absolute',
              bottom: '12px',
              left: '14px',
              backgroundColor: 'var(--bg-card)',
              border: '1px solid var(--border-subtle)',
              borderRadius: 'var(--radius-sm)',
              padding: '6px 12px',
              fontSize: '12px',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
            }}
          >
            <span>🟢 Normal</span>
            <span>•</span>
            <span>🟡 Watch</span>
            <span>•</span>
            <span>🟠 Warning</span>
          </div>
        </div>

        {/* Selected Zone Info Panel */}
        <div className="ps-earthwake-info-panel">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <h3 style={{ fontSize: '16px', fontWeight: 700, color: 'var(--text-primary)' }}>
                  {activeZone.name}
                </h3>
                <span
                  className="ps-trend-pill"
                  style={{
                    backgroundColor: activeZone.severity === 'WARNING' ? 'var(--risk-warning-bg)' : 'var(--risk-safe-bg)',
                    color: activeZone.severity === 'WARNING' ? 'var(--risk-warning-text)' : 'var(--risk-safe-text)',
                    fontSize: '11.5px',
                  }}
                >
                  {activeZone.activityLevel} Activity
                </span>
              </div>
              <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                {activeZone.summary}
              </p>
            </div>

            <button
              type="button"
              className="ps-btn ps-btn-secondary"
              style={{ fontSize: '13px', padding: '6px 14px' }}
              onClick={() => setShowFullDetails(!showFullDetails)}
            >
              {showFullDetails ? 'Hide Details ▲' : 'View Details ▼'}
            </button>
          </div>

          {/* Progressive Disclosure: Details */}
          {showFullDetails && (
            <div className="ps-details-drawer">
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '10px' }}>
                <div style={{ padding: '8px 12px', backgroundColor: 'var(--bg-card)', borderRadius: 'var(--radius-sm)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Location & Distance</div>
                  <div style={{ fontSize: '13.5px', fontWeight: 600, color: 'var(--text-primary)' }}>{activeZone.distance}</div>
                </div>
                <div style={{ padding: '8px 12px', backgroundColor: 'var(--bg-card)', borderRadius: 'var(--radius-sm)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Detection Time</div>
                  <div style={{ fontSize: '13.5px', fontWeight: 600, color: 'var(--text-primary)' }}>{activeZone.detectedTime}</div>
                </div>
                <div style={{ padding: '8px 12px', backgroundColor: 'var(--bg-card)', borderRadius: 'var(--radius-sm)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Recent Trend</div>
                  <div style={{ fontSize: '13.5px', fontWeight: 600, color: 'var(--text-primary)' }}>Stable Baseline</div>
                </div>
                <div style={{ padding: '8px 12px', backgroundColor: 'var(--bg-card)', borderRadius: 'var(--radius-sm)' }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Risk Impact</div>
                  <div style={{ fontSize: '13.5px', fontWeight: 600, color: 'var(--text-primary)' }}>Low slope hazard risk</div>
                </div>
              </div>

              {/* Advanced Technical Details ▼ */}
              <div style={{ marginTop: '8px' }}>
                <button
                  type="button"
                  style={{ fontSize: '12px', color: 'var(--text-muted)', textDecoration: 'underline' }}
                  onClick={() => setShowAdvancedDetails(!showAdvancedDetails)}
                >
                  {showAdvancedDetails ? 'Hide Advanced Details ▲' : 'Advanced Details ▼'}
                </button>

                {showAdvancedDetails && (
                  <div className="ps-advanced-section">
                    <div>Ground Acceleration: {activeZone.acceleration} g (Safe &lt; 0.15 g)</div>
                    <div>Seismic Vibration: {activeZone.vibration} mm/s (Safe &lt; 1.0 mm/s)</div>
                    <div>Ground Displacement: {activeZone.displacement} mm</div>
                    <div>Telemetry Quality: 99.8% (Valid)</div>
                    <div>Sensor Station: `s-earthwake-${activeZone.id}`</div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* 4. Earth Wake + PRE-SHIELD Connected Insight (Section 20) */}
      <div className="ps-action-card">
        <span className="ps-action-icon">🛡️</span>
        <div>
          <div className="ps-action-title">
            {overallStatus === 'SAFE'
              ? '🟢 Risk Stable'
              : '🟠 Risk Increasing'}
          </div>
          <div className="ps-action-desc">
            {overallStatus === 'SAFE'
              ? 'Earth Wake activity and environmental conditions confirm nominal ground stability across this sector.'
              : 'Earth Wake vibration and environmental conditions indicate increasing slope vulnerability.'}
          </div>
          <div style={{ marginTop: '6px', fontSize: '13px', fontWeight: 600, color: 'var(--primary-emerald)' }}>
            Recommended: Continue standard monitoring.
          </div>
        </div>
      </div>
    </div>
  );
};
