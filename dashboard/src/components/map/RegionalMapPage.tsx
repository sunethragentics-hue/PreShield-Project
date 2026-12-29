import React, { useState, useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { LocationItem } from '../../data/indiaLocations';
import { PRIMARY_MONITORED_LOCATIONS } from '../../data/indiaLocations';
import type { MonitoredLocation } from '../../types/dashboard';
import { LEVEL_META, normalizeLevel } from '../../utils/simpleStatus';

export interface RegionalMapPageProps {
  currentLocation: LocationItem;
  locations: MonitoredLocation[];
  onSelectAndNavigate: (locItem: LocationItem) => void;
  onChangeLocationClick: () => void;
}

export const RegionalMapPage: React.FC<RegionalMapPageProps> = ({
  currentLocation,
  locations,
  onSelectAndNavigate,
}) => {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const leafletMapRef = useRef<L.Map | null>(null);
  const markersGroupRef = useRef<L.LayerGroup | null>(null);
  const initialCenterRef = useRef<[number, number]>([currentLocation.latitude, currentLocation.longitude]);

  const [filter, setFilter] = useState<'all' | 'safe' | 'watch' | 'warning' | 'critical'>('all');
  const [picked, setPicked] = useState<LocationItem>(currentLocation);

  useEffect(() => {
    if (!mapContainerRef.current || leafletMapRef.current) return;

    const map = L.map(mapContainerRef.current, {
      center: initialCenterRef.current,
      zoom: 6,
      zoomControl: true,
      attributionControl: false,
    });

    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}', {
      maxZoom: 18,
    }).addTo(map);

    markersGroupRef.current = L.layerGroup().addTo(map);
    leafletMapRef.current = map;

    return () => {
      map.remove();
      leafletMapRef.current = null;
      markersGroupRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!leafletMapRef.current) return;
    leafletMapRef.current.flyTo([currentLocation.latitude, currentLocation.longitude], 7, { duration: 0.7 });
  }, [currentLocation]);

  useEffect(() => {
    if (!leafletMapRef.current || !markersGroupRef.current) return;
    markersGroupRef.current.clearLayers();

    PRIMARY_MONITORED_LOCATIONS.forEach((loc) => {
      const match = locations.find((m) => m.id === loc.id);
      const level = normalizeLevel(match?.severity || loc.risk);
      if (filter !== 'all' && level !== filter) return;
      const meta = LEVEL_META[level];
      const isSelected = loc.id === picked.id;

      const icon = L.divIcon({
        className: 'sui-map-dot-icon',
        html: `<div style="
          width: ${isSelected ? '24px' : '18px'};
          height: ${isSelected ? '24px' : '18px'};
          border-radius: 50%;
          background: ${meta.color};
          border: 3px solid #ffffff;
          box-shadow: 0 2px 10px rgba(0,0,0,0.32);
          cursor: pointer;
        "></div>`,
        iconSize: [24, 24],
        iconAnchor: [12, 12],
      });

      const marker = L.marker([loc.latitude, loc.longitude], { icon }).addTo(markersGroupRef.current!);
      marker.bindTooltip(`${loc.name} · ${meta.shortLabel}`, { direction: 'top', offset: [0, -10] });
      marker.on('click', () => {
        setPicked(loc);
        leafletMapRef.current?.flyTo([loc.latitude, loc.longitude], 8, { duration: 0.6 });
      });
    });
  }, [filter, picked, locations]);

  const pickedMatch = locations.find((m) => m.id === picked.id);
  const pickedLevel = normalizeLevel(pickedMatch?.severity || picked.risk);
  const pickedMeta = LEVEL_META[pickedLevel];

  return (
    <div className="sui-container">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12, marginBottom: 16 }}>
        <h1 style={{ margin: 0, fontSize: 26, fontWeight: 800, letterSpacing: '-0.02em' }}>Safety Map</h1>

        <div className="sui-seg-group">
          {([
            ['all', 'All'],
            ['safe', '🟢 Safe'],
            ['watch', '🟡 Watch'],
            ['warning', '🟠 Warning'],
            ['critical', '🔴 Danger'],
          ] as const).map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={`sui-seg-btn ${filter === key ? 'active' : ''}`}
              onClick={() => setFilter(key)}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="sui-map-card">
        <div ref={mapContainerRef} className="sui-map-canvas" />

        <div className="sui-map-overlay-card">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, marginBottom: 6 }}>
            <strong style={{ fontSize: 17 }}>📍 {picked.name}</strong>
            <span className={`sui-pill ${pickedLevel}`}>{pickedMeta.shortLabel}</span>
          </div>

          <div style={{ fontSize: 13, color: 'var(--sui-text-soft)', marginBottom: 12 }}>
            {picked.state}
          </div>

          <div style={{ display: 'flex', gap: 10, fontSize: 13, fontWeight: 600, marginBottom: 14, color: 'var(--sui-text)' }}>
            <span>🌧️ {picked.rainfall}mm</span>
            <span>💧 {picked.waterLevel}m</span>
            <span>🌱 {picked.soilMoisture}%</span>
          </div>

          <button
            type="button"
            className="sui-btn sui-btn-primary"
            style={{ width: '100%' }}
            onClick={() => onSelectAndNavigate(picked)}
          >
            Open {picked.name} →
          </button>
        </div>
      </div>
    </div>
  );
};
