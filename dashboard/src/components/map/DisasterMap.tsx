import React, { useState, useRef, useEffect, useCallback } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { MonitoredLocation, SeverityLevel } from '../../types/dashboard';
import { formatRelativeTime } from '../../utils/formatters';
import './DisasterMap.css';

export interface DisasterMapProps {
  locations: MonitoredLocation[];
  selectedLocationId?: string | null;
  onSelectLocation?: (location: MonitoredLocation) => void;
  onOpenDetails?: (location: MonitoredLocation) => void;
  filterDisaster?: string;
  onFilterDisasterChange?: (filter: string) => void;
  filterSeverity?: string;
  onFilterSeverityChange?: (filter: string) => void;
}

type MapLayerType = 'satellite' | 'dark' | 'terrain';

const TILE_LAYERS: Record<MapLayerType, { url: string; attribution: string; maxZoom: number }> = {
  satellite: {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attribution: '&copy; Esri &mdash; High-Resolution Satellite Earth Imagery',
    maxZoom: 18,
  },
  dark: {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}',
    attribution: '&copy; Esri &mdash; Dark Gray Canvas',
    maxZoom: 18,
  },
  terrain: {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}',
    attribution: '&copy; Esri &mdash; Geological Shaded Relief &amp; Topography',
    maxZoom: 18,
  },
};

export const DisasterMap: React.FC<DisasterMapProps> = ({
  locations,
  selectedLocationId,
  onSelectLocation,
  onOpenDetails,
  filterDisaster = 'ALL',
  onFilterDisasterChange,
  filterSeverity = 'ALL',
  onFilterSeverityChange,
}) => {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const leafletMapRef = useRef<L.Map | null>(null);
  const tileLayerRef = useRef<L.TileLayer | null>(null);
  const markersLayerRef = useRef<L.LayerGroup | null>(null);

  const [activeLayer, setActiveLayer] = useState<MapLayerType>('satellite');
  const [is3DMode, setIs3DMode] = useState<boolean>(true);
  const [activeInfoLoc, setActiveInfoLoc] = useState<MonitoredLocation | null>(null);

  // Sync selected location from props
  useEffect(() => {
    if (selectedLocationId) {
      const found = locations.find((l) => l.id === selectedLocationId);
      if (found) setActiveInfoLoc(found);
    }
  }, [selectedLocationId, locations]);

  // Marker color helper
  const getMarkerColor = (severity: SeverityLevel) => {
    switch (severity) {
      case 'CRITICAL':
        return '#ef4444';
      case 'WARNING':
        return '#f59e0b';
      case 'NORMAL':
        return '#10b981';
      case 'MONITORING':
      default:
        return '#3b82f6';
    }
  };

  // Marker selection callback
  const handleMarkerClick = useCallback(
    (loc: MonitoredLocation) => {
      setActiveInfoLoc(loc);
      if (onSelectLocation) onSelectLocation(loc);
      if (leafletMapRef.current) {
        leafletMapRef.current.flyTo([loc.latitude, loc.longitude], 9, {
          duration: 1.2,
        });
      }
    },
    [onSelectLocation]
  );

  // Initialize Leaflet Map
  useEffect(() => {
    if (!mapContainerRef.current || leafletMapRef.current) return;

    // Center on Southern India monitoring basin (Karnataka / Western Ghats)
    const map = L.map(mapContainerRef.current, {
      center: [13.2, 76.5],
      zoom: 7,
      minZoom: 5,
      maxZoom: 18,
      zoomControl: false,
      attributionControl: false,
    });

    // Add custom zoom control at top right
    L.control.zoom({ position: 'topright' }).addTo(map);

    // Initial tile layer (Satellite by default)
    const layerConf = TILE_LAYERS[activeLayer];
    const tileLayer = L.tileLayer(layerConf.url, {
      attribution: layerConf.attribution,
      maxZoom: layerConf.maxZoom,
    }).addTo(map);

    const markersGroup = L.layerGroup().addTo(map);

    leafletMapRef.current = map;
    tileLayerRef.current = tileLayer;
    markersLayerRef.current = markersGroup;

    return () => {
      map.remove();
      leafletMapRef.current = null;
    };
  }, []);

  // Update Tile Layer when layer type changes
  useEffect(() => {
    if (!leafletMapRef.current || !tileLayerRef.current) return;
    const map = leafletMapRef.current;
    map.removeLayer(tileLayerRef.current);

    const layerConf = TILE_LAYERS[activeLayer];
    const newLayer = L.tileLayer(layerConf.url, {
      attribution: layerConf.attribution,
      maxZoom: layerConf.maxZoom,
    }).addTo(map);

    tileLayerRef.current = newLayer;
  }, [activeLayer]);

  // Update Markers dynamically whenever locations or selection change
  useEffect(() => {
    if (!leafletMapRef.current || !markersLayerRef.current) return;
    const markersGroup = markersLayerRef.current;
    markersGroup.clearLayers();

    locations.forEach((loc) => {
      const isSelected = activeInfoLoc?.id === loc.id;
      const isSevere = loc.severity === 'CRITICAL' || loc.severity === 'WARNING';
      const color = getMarkerColor(loc.severity);

      // Create rich HTML marker with glowing radar pulses
      const customIcon = L.divIcon({
        className: 'leaflet-custom-marker-wrapper',
        html: `
          <div class="leaflet-disaster-marker ${isSelected ? 'is-selected' : ''} ${isSevere ? 'is-pulsing' : ''}">
            ${
              isSevere
                ? `<div class="marker-radar-ring" style="border-color: ${color};"></div>
                   <div class="marker-radar-ring ring-delayed" style="border-color: ${color};"></div>`
                : ''
            }
            <div class="marker-pin-core" style="background: ${color}; box-shadow: 0 0 10px ${color};">
              <span class="marker-inner-dot"></span>
            </div>
            <div class="marker-name-tag ${isSelected ? 'tag-selected' : ''}">
              ${loc.shortName}
            </div>
          </div>
        `,
        iconSize: [36, 36],
        iconAnchor: [18, 18],
      });

      const marker = L.marker([loc.latitude, loc.longitude], { icon: customIcon });
      marker.on('click', () => {
        handleMarkerClick(loc);
      });

      markersGroup.addLayer(marker);
    });
  }, [locations, activeInfoLoc, handleMarkerClick]);

  // Reset view to overview bounds
  const handleResetOverview = () => {
    if (leafletMapRef.current) {
      leafletMapRef.current.flyTo([13.2, 76.5], 7, { duration: 1.0 });
    }
  };

  return (
    <div className="disaster-map-container" id="disaster-monitoring-map">
      {/* Top Map Header & Filters Bar */}
      <div className="map-header-bar">
        <div className="map-title-group">
          <h2 className="map-title">
            <span>🛰️</span> Real Satellite &amp; Terrain Hazard Map
          </h2>
          <span className="map-location-badge">
            {locations.length} Stations Active
          </span>
        </div>

        {/* Filters and Layer Switchers */}
        <div className="map-filters-row">
          {/* Layer Selector: Satellite / Dark / Terrain */}
          <div className="filter-group layer-switcher-group">
            <span className="filter-label">Layer:</span>
            <button
              type="button"
              className={`filter-btn ${activeLayer === 'satellite' ? 'active' : ''}`}
              onClick={() => setActiveLayer('satellite')}
              title="High-Resolution Satellite Imagery"
            >
              🛰️ Satellite
            </button>
            <button
              type="button"
              className={`filter-btn ${activeLayer === 'dark' ? 'active' : ''}`}
              onClick={() => setActiveLayer('dark')}
              title="Dark Matter Tactical Radar"
            >
              🌑 Dark
            </button>
            <button
              type="button"
              className={`filter-btn ${activeLayer === 'terrain' ? 'active' : ''}`}
              onClick={() => setActiveLayer('terrain')}
              title="Geological Shaded Relief & Elevation"
            >
              ⛰️ Terrain
            </button>
          </div>

          {/* 3D Perspective Toggle Button */}
          <button
            type="button"
            className={`map-3d-btn ${is3DMode ? 'active' : ''}`}
            onClick={() => setIs3DMode(!is3DMode)}
            title="Toggle Aerial 3D Tilt View"
          >
            📐 3D Tilt {is3DMode ? 'ON' : 'OFF'}
          </button>

          {/* Disaster Type Filter */}
          <div className="filter-group">
            <span className="filter-label">Disaster:</span>
            {['ALL', 'FLOOD', 'LANDSLIDE', 'EARTHQUAKE'].map((d) => (
              <button
                key={d}
                type="button"
                className={`filter-btn ${filterDisaster === d ? 'active' : ''}`}
                onClick={() => onFilterDisasterChange?.(d)}
              >
                {d === 'ALL' ? 'All' : d.charAt(0) + d.slice(1).toLowerCase()}
              </button>
            ))}
          </div>

          {/* Severity Filter */}
          <div className="filter-group">
            <span className="filter-label">Severity:</span>
            {[
              { id: 'ALL', label: 'All', cls: '' },
              { id: 'NORMAL', label: 'Normal', cls: 'filter-normal' },
              { id: 'WARNING', label: 'Warning', cls: 'filter-warning' },
              { id: 'CRITICAL', label: 'Critical', cls: 'filter-critical' },
            ].map((s) => (
              <button
                key={s.id}
                type="button"
                className={`filter-btn ${s.cls} ${filterSeverity === s.id ? 'active' : ''}`}
                onClick={() => onFilterSeverityChange?.(s.id)}
              >
                {s.label}
              </button>
            ))}
          </div>

          {/* Location Jump Selector */}
          <div className="filter-group">
            <span className="filter-label">Focus:</span>
            <select
              className="location-select"
              value={activeInfoLoc?.id || ''}
              onChange={(e) => {
                const target = locations.find((l) => l.id === e.target.value);
                if (target) handleMarkerClick(target);
              }}
            >
              <option value="">All Stations</option>
              {locations.map((loc) => (
                <option key={loc.id} value={loc.id}>
                  {loc.shortName} ({loc.severity})
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Map Viewport Area with optional 3D Perspective Tilt */}
      <div className={`map-viewport-wrapper ${is3DMode ? 'is-3d-perspective' : ''}`}>
        {/* Real Leaflet Map Container */}
        <div ref={mapContainerRef} className="real-leaflet-map-canvas" />

        {/* 3D Horizon Atmosphere Gradient in 3D Mode */}
        {is3DMode && <div className="map-horizon-overlay" />}

        {/* Quick Reset Button Overlay */}
        <button
          type="button"
          className="map-fly-reset-btn"
          onClick={handleResetOverview}
          title="Reset to Regional Overview"
        >
          ↺ Reset View
        </button>

        {/* Map Legend */}
        <div className="map-legend">
          <span className="legend-title">Hazard Status:</span>
          <span className="legend-item">
            <span className="legend-dot dot-normal"></span> Normal
          </span>
          <span className="legend-item">
            <span className="legend-dot dot-warning"></span> Warning
          </span>
          <span className="legend-item">
            <span className="legend-dot dot-critical"></span> Critical
          </span>
          <span className="legend-item">
            <span className="legend-dot dot-monitoring"></span> Monitoring
          </span>
        </div>

        {/* Compact Info Card on Map */}
        {activeInfoLoc && (
          <div className="map-info-card" onClick={(e) => e.stopPropagation()}>
            <div className="info-card-header">
              <div className="info-card-title-group">
                <h3>{activeInfoLoc.name}</h3>
                <span className="info-card-subtitle">{activeInfoLoc.region}</span>
              </div>
              <button
                type="button"
                className="info-card-close"
                onClick={() => setActiveInfoLoc(null)}
                title="Close"
              >
                ✕
              </button>
            </div>

            <div className="info-card-grid">
              <div className="info-card-item">
                <span className="info-card-label">Current Status</span>
                <span
                  className="info-card-val"
                  style={{ color: getMarkerColor(activeInfoLoc.severity) }}
                >
                  {activeInfoLoc.severity === 'CRITICAL' && '🔴 '}
                  {activeInfoLoc.severity === 'WARNING' && '🟡 '}
                  {activeInfoLoc.severity === 'NORMAL' && '🟢 '}
                  {activeInfoLoc.severity === 'MONITORING' && '🔵 '}
                  {activeInfoLoc.status}
                </span>
              </div>

              <div className="info-card-item">
                <span className="info-card-label">Hazard Type</span>
                <span className="info-card-val">
                  {activeInfoLoc.disasterType === 'FLOOD'
                    ? '🌧️ Flood'
                    : activeInfoLoc.disasterType === 'LANDSLIDE'
                    ? '⛰️ Landslide'
                    : '🌎 Earthquake'}
                </span>
              </div>

              <div className="info-card-item">
                <span className="info-card-label">Trend</span>
                <span className="info-card-val">
                  {activeInfoLoc.trend === 'Rising' ? '↑ Rising' : '→ Stable'}
                </span>
              </div>

              <div className="info-card-item">
                <span className="info-card-label">Anomaly</span>
                <span className="info-card-val">
                  {activeInfoLoc.anomalyDetected ? '⚠️ Detected' : '✓ Normal'}
                </span>
              </div>

              <div className="info-card-item" style={{ gridColumn: 'span 2' }}>
                <span className="info-card-label">Last Evaluated</span>
                <span className="info-card-val">
                  {formatRelativeTime(activeInfoLoc.lastUpdated)}
                </span>
              </div>
            </div>

            {/* Affected Sensors */}
            <div className="info-card-sensors">
              <span className="info-card-label">Live Sensor Measurements:</span>
              <div className="sensors-tag-list">
                {activeInfoLoc.sensors.map((s) => (
                  <span
                    key={s.id}
                    className={`sensor-mini-tag ${
                      s.isAnomaly || s.trend === 'RISING' ? 'affected' : ''
                    }`}
                  >
                    {s.name} {s.trend === 'RISING' ? '↑' : ''} ({s.currentValue} {s.unit})
                  </span>
                ))}
              </div>
            </div>

            {/* Action to view full details modal */}
            <button
              type="button"
              className="info-card-btn"
              onClick={() => onOpenDetails?.(activeInfoLoc)}
            >
              <span>View Full Station Details</span>
              <span>→</span>
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
