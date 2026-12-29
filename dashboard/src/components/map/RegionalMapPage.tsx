import React, { useState, useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { LocationItem } from '../../data/indiaLocations';
import { PRIMARY_MONITORED_LOCATIONS } from '../../data/indiaLocations';
import type { MonitoredLocation } from '../../types/dashboard';

export interface RegionalMapPageProps {
  currentLocation: LocationItem;
  locations: MonitoredLocation[];
  onSelectAndNavigate: (locItem: LocationItem) => void;
  onChangeLocationClick: () => void;
}

export const RegionalMapPage: React.FC<RegionalMapPageProps> = ({
  currentLocation,
  locations: _locations,
  onSelectAndNavigate,
  onChangeLocationClick,
}) => {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const leafletMapRef = useRef<L.Map | null>(null);
  const markersGroupRef = useRef<L.LayerGroup | null>(null);

  const [severityFilter, setSeverityFilter] = useState<string>('ALL');
  const [activePopupLoc, setActivePopupLoc] = useState<LocationItem | null>(currentLocation);

  const getMarkerColor = (risk: string) => {
    switch (risk) {
      case 'CRITICAL': return '#ef4444';
      case 'WARNING': return '#f97316';
      case 'WATCH': return '#f59e0b';
      case 'SAFE':
      default: return '#10b981';
    }
  };

  // Initialize or re-center Leaflet Map
  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!leafletMapRef.current) {
      const map = L.map(mapContainerRef.current, {
        center: [currentLocation.latitude, currentLocation.longitude],
        zoom: 7,
        zoomControl: true,
      });

      // Warm, clean CartoDB Voyager / Positron tiles for environmental calm look
      L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; CartoDB &mdash; Environmental Hazard Grid',
        maxZoom: 18,
      }).addTo(map);

      const markersGroup = L.layerGroup().addTo(map);
      markersGroupRef.current = markersGroup;
      leafletMapRef.current = map;
    } else {
      leafletMapRef.current.flyTo([currentLocation.latitude, currentLocation.longitude], 8, {
        duration: 1.0,
      });
    }
  }, [currentLocation]);

  // Update Markers when filter changes
  useEffect(() => {
    if (!leafletMapRef.current || !markersGroupRef.current) return;
    markersGroupRef.current.clearLayers();

    const displayLocations = PRIMARY_MONITORED_LOCATIONS.filter((loc) => {
      if (severityFilter === 'ALL') return true;
      return loc.risk === severityFilter;
    });

    displayLocations.forEach((loc) => {
      const color = getMarkerColor(loc.risk);
      const isSelected = loc.id === currentLocation.id;

      const markerHtml = `
        <div style="
          width: ${isSelected ? '26px' : '20px'};
          height: ${isSelected ? '26px' : '20px'};
          background-color: ${color};
          border: 2.5px solid #ffffff;
          border-radius: 50%;
          box-shadow: 0 2px 6px rgba(0,0,0,0.3);
          display: flex;
          align-items: center;
          justify-content: center;
          cursor: pointer;
          transition: transform 0.15s ease;
        ">
        </div>
      `;

      const icon = L.divIcon({
        html: markerHtml,
        className: 'ps-custom-map-pin',
        iconSize: [26, 26],
        iconAnchor: [13, 13],
      });

      const marker = L.marker([loc.latitude, loc.longitude], { icon });
      marker.on('click', () => {
        setActivePopupLoc(loc);
        leafletMapRef.current?.flyTo([loc.latitude, loc.longitude], 8, { duration: 0.8 });
      });

      marker.addTo(markersGroupRef.current!);
    });
  }, [severityFilter, currentLocation]);

  return (
    <div className="ps-main-container">
      {/* Header */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          marginBottom: '16px',
          flexWrap: 'wrap',
          gap: '12px',
        }}
      >
        <div>
          <div style={{ fontSize: '13px', fontWeight: 700, color: 'var(--primary-emerald)', letterSpacing: '0.08em' }}>
            REGIONAL HAZARD OVERVIEW
          </div>
          <h1 style={{ fontSize: '24px', fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
            Interactive Risk Map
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

      {/* Filter Row */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px', flexWrap: 'wrap' }}>
        <span style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Show:</span>
        {['ALL', 'SAFE', 'WATCH', 'WARNING'].map((f) => (
          <button
            key={f}
            type="button"
            className={`ps-quick-pill ${severityFilter === f ? 'active' : ''}`}
            style={severityFilter === f ? { backgroundColor: 'var(--primary-emerald)', color: '#fff' } : {}}
            onClick={() => setSeverityFilter(f)}
          >
            {f === 'ALL' ? 'All Stations' : f === 'SAFE' ? '🟢 Safe' : f === 'WATCH' ? '🟡 Watch' : '🟠 Warning'}
          </button>
        ))}
      </div>

      {/* Map View & Floating Selection Panel */}
      <div style={{ position: 'relative', width: '100%', height: '520px', borderRadius: 'var(--radius-xl)', overflow: 'hidden', border: '1px solid var(--border-card)' }}>
        <div ref={mapContainerRef} style={{ width: '100%', height: '100%' }} />

        {/* Selected Location Overlay Panel */}
        {activePopupLoc && (
          <div
            style={{
              position: 'absolute',
              bottom: '20px',
              left: '20px',
              maxWidth: '340px',
              width: 'calc(100% - 40px)',
              backgroundColor: 'var(--bg-card)',
              border: '1px solid var(--border-subtle)',
              borderRadius: 'var(--radius-lg)',
              padding: '16px',
              boxShadow: 'var(--shadow-dropdown)',
              zIndex: 1000,
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
              <div style={{ fontSize: '16px', fontWeight: 700, color: 'var(--text-primary)' }}>
                📍 {activePopupLoc.name}
              </div>
              <span
                className="ps-trend-pill"
                style={{
                  backgroundColor: activePopupLoc.risk === 'SAFE' ? 'var(--risk-safe-bg)' : 'var(--risk-watch-bg)',
                  color: activePopupLoc.risk === 'SAFE' ? 'var(--risk-safe-text)' : 'var(--risk-watch-text)',
                  fontSize: '11px',
                }}
              >
                {activePopupLoc.risk === 'SAFE' ? '🟢 Safe' : '🟡 Watch'}
              </span>
            </div>

            <div style={{ fontSize: '12.5px', color: 'var(--text-secondary)', marginBottom: '12px' }}>
              {activePopupLoc.state} • Rainfall: {activePopupLoc.rainfall} mm • Water Level: {activePopupLoc.waterLevel} m
            </div>

            <button
              type="button"
              className="ps-btn ps-btn-primary"
              style={{ width: '100%', padding: '8px 14px', fontSize: '13px' }}
              onClick={() => onSelectAndNavigate(activePopupLoc)}
            >
              Go to Overview →
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
