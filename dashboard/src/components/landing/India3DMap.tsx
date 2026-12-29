import React, { useState, useEffect, useRef, useMemo, useCallback } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import {
  INDIAN_STATES,
  PRIMARY_MONITORED_LOCATIONS,
  type StateGeoInfo,
  type LocationItem,
  getDistrictsForState,
  getDistrictLocationItem,
  type DistrictItem,
} from '../../data/indiaLocations';

export interface India3DMapProps {
  selectedStateCode?: string;
  onSelectState: (state: StateGeoInfo) => void;
  onSelectDistrict?: (locationItem: LocationItem) => void;
  onOpenStateOverview: (state: StateGeoInfo, districtName?: string) => void;
}

// Available Tile Layers
const TILE_LAYERS = {
  voyager: {
    name: '🗺️ Clean Geographic',
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}',
    attribution: '&copy; Esri &mdash; World Topographic Map',
    maxZoom: 18,
  },
  satellite: {
    name: '🛰️ Satellite Earth',
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attribution: '&copy; Esri &mdash; High-Resolution Earth Imagery',
    maxZoom: 18,
  },
  dark: {
    name: '🌙 Command Radar',
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}',
    attribution: '&copy; Esri &mdash; Dark Gray Canvas',
    maxZoom: 18,
  },
};

type TileLayerKey = keyof typeof TILE_LAYERS;

// Helper to get status color
const getRiskColor = (risk: string) => {
  switch (risk) {
    case 'CRITICAL':
      return '#ef4444';
    case 'WARNING':
      return '#f97316';
    case 'WATCH':
      return '#f59e0b';
    case 'SAFE':
    default:
      return '#10b981';
  }
};

export const India3DMap: React.FC<India3DMapProps> = ({
  selectedStateCode = 'KA',
  onSelectState,
  onSelectDistrict,
  onOpenStateOverview,
}) => {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const leafletMapRef = useRef<L.Map | null>(null);
  const tileLayerRef = useRef<L.TileLayer | null>(null);
  const markersLayerRef = useRef<L.LayerGroup | null>(null);

  const [mapLevel, setMapLevel] = useState<'INDIA' | 'CITY'>('INDIA');
  const [activeStateCode, setActiveStateCode] = useState<string>(selectedStateCode);
  const [activeTileLayer, setActiveTileLayer] = useState<TileLayerKey>('voyager');
  const [activeRegionFilter, setActiveRegionFilter] = useState<string>('All');
  const [districtSearch, setDistrictSearch] = useState<string>('');
  const [selectedDistrict, setSelectedDistrict] = useState<DistrictItem | null>(null);

  // Current active state object
  const currentState = useMemo(() => {
    return INDIAN_STATES.find((s) => s.code === activeStateCode) || INDIAN_STATES.find((s) => s.code === 'KA')!;
  }, [activeStateCode]);

  // Marked districts in current state
  const markedDistricts = useMemo(() => {
    return getDistrictsForState(currentState.code);
  }, [currentState]);

  // Filtered districts by search term
  const filteredDistricts = useMemo(() => {
    if (!districtSearch.trim()) return markedDistricts;
    const q = districtSearch.toLowerCase();
    return markedDistricts.filter(
      (d) => d.name.toLowerCase().includes(q) || d.disasterType.toLowerCase().includes(q)
    );
  }, [markedDistricts, districtSearch]);

  // Sync selectedStateCode prop if changed externally
  const [prevSelectedStateCode, setPrevSelectedStateCode] = useState(selectedStateCode);
  if (selectedStateCode && selectedStateCode !== prevSelectedStateCode) {
    setPrevSelectedStateCode(selectedStateCode);
    setActiveStateCode(selectedStateCode);
  }

  // 1. INITIALIZE LEAFLET MAP
  useEffect(() => {
    if (!mapContainerRef.current || leafletMapRef.current) return;

    // Center on Indian Subcontinent
    const map = L.map(mapContainerRef.current, {
      center: [22.8, 79.6],
      zoom: 5,
      minZoom: 4.5,
      maxZoom: 18,
      zoomControl: false,
      attributionControl: false,
      maxBounds: [
        [5.0, 65.0],
        [38.5, 99.5],
      ],
      maxBoundsViscosity: 0.8,
    });

    // Custom Zoom controls at top-right
    L.control.zoom({ position: 'topright' }).addTo(map);

    // Initial Tile Layer
    const layerConf = TILE_LAYERS.voyager;
    const tileLayer = L.tileLayer(layerConf.url, {
      attribution: layerConf.attribution,
      maxZoom: layerConf.maxZoom,
    }).addTo(map);

    const markersGroup = L.layerGroup().addTo(map);

    leafletMapRef.current = map;
    tileLayerRef.current = tileLayer;
    markersLayerRef.current = markersGroup;

    // Invalidate size after layout mounts to ensure 100% full render without blank spaces
    const resizeTimer = setTimeout(() => {
      map.invalidateSize();
    }, 150);

    const handleWindowResize = () => {
      map.invalidateSize();
    };
    window.addEventListener('resize', handleWindowResize);

    return () => {
      clearTimeout(resizeTimer);
      window.removeEventListener('resize', handleWindowResize);
      map.remove();
      leafletMapRef.current = null;
    };
  }, []);

  // 2. SWITCH TILE LAYER
  useEffect(() => {
    if (!leafletMapRef.current || !tileLayerRef.current) return;
    const map = leafletMapRef.current;
    map.removeLayer(tileLayerRef.current);

    const layerConf = TILE_LAYERS[activeTileLayer];
    const newLayer = L.tileLayer(layerConf.url, {
      attribution: layerConf.attribution,
      maxZoom: layerConf.maxZoom,
    }).addTo(map);

    tileLayerRef.current = newLayer;
  }, [activeTileLayer]);

  // Drilldown to State Level
  const handleDrillIntoState = useCallback((state: StateGeoInfo) => {
    setActiveStateCode(state.code);
    setMapLevel('CITY');
    onSelectState(state);

    if (leafletMapRef.current) {
      leafletMapRef.current.flyTo(state.center, 7.8, {
        duration: 1.2,
      });
    }
  }, [onSelectState]);

  // 3. RENDER MARKERS ACCORDING TO CURRENT LEVEL (INDIA vs CITY)
  useEffect(() => {
    if (!leafletMapRef.current || !markersLayerRef.current) return;
    const markersGroup = markersLayerRef.current;
    markersGroup.clearLayers();

    if (mapLevel === 'INDIA') {
      // -------------------------------------------------------------
      // LEVEL 1: ALL INDIA VIEW - Plot All States & Key Hubs
      // -------------------------------------------------------------
      const statesToDisplay = INDIAN_STATES.filter((st) => {
        if (activeRegionFilter === 'All') return true;
        return st.region === activeRegionFilter;
      });

      // Render State Badges
      statesToDisplay.forEach((state) => {
        const isSelected = state.code === activeStateCode;
        const color = getRiskColor(state.risk);

        const markerHtml = `
          <div class="ps-state-marker-badge ${isSelected ? 'is-active' : ''}" title="${state.name} (${state.districtsCount} Districts)">
            <span class="status-dot" style="background-color: ${color}; box-shadow: 0 0 8px ${color}"></span>
            <span><strong>${state.code}</strong> ${state.name}</span>
          </div>
        `;

        const icon = L.divIcon({
          html: markerHtml,
          className: 'ps-state-marker-wrapper',
          iconSize: [120, 28],
          iconAnchor: [60, 14],
        });

        const marker = L.marker(state.center, { icon });
        marker.on('click', () => {
          handleDrillIntoState(state);
        });

        marker.addTo(markersGroup);
      });

      // Render Primary National Hubs with Pulsing Ring
      PRIMARY_MONITORED_LOCATIONS.forEach((hub) => {
        const color = getRiskColor(hub.risk);
        const hubHtml = `
          <div style="
            position: relative;
            display: flex;
            align-items: center;
            justify-content: center;
            width: 22px;
            height: 22px;
            cursor: pointer;
          " title="★ ${hub.name} (${hub.state}) - Monitored Station">
            <div style="
              position: absolute;
              width: 100%;
              height: 100%;
              border-radius: 50%;
              background-color: ${color};
              opacity: 0.35;
              animation: psSkeletonShimmer 2s infinite;
            "></div>
            <div style="
              width: 10px;
              height: 10px;
              border-radius: 50%;
              background-color: ${color};
              border: 2px solid #ffffff;
              box-shadow: 0 2px 6px rgba(0,0,0,0.5);
            "></div>
          </div>
        `;

        const icon = L.divIcon({
          html: hubHtml,
          className: 'ps-state-marker-wrapper',
          iconSize: [22, 22],
          iconAnchor: [11, 11],
        });

        const marker = L.marker([hub.latitude, hub.longitude], { icon });
        marker.on('click', () => {
          const st = INDIAN_STATES.find((s) => s.code === hub.stateCode);
          if (st) {
            handleDrillIntoState(st);
          }
        });

        marker.addTo(markersGroup);
      });
    } else {
      // -------------------------------------------------------------
      // LEVEL 2: STATE / CITY VIEW - Plot All Marked Districts/Places
      // -------------------------------------------------------------
      markedDistricts.forEach((district) => {
        const color = getRiskColor(district.risk);
        const isSelected = selectedDistrict?.id === district.id;

        const cardHtml = `
          <div class="ps-district-marker-card ${isSelected ? 'is-selected' : ''}" style="${isSelected ? 'border-color: #10b981; background: rgba(6, 78, 59, 0.95);' : ''}">
            <div class="district-header">
              <span style="display: flex; align-items: center; gap: 4px;">
                <span style="width: 7px; height: 7px; border-radius: 50%; background-color: ${color}; display: inline-block;"></span>
                <span>${district.name}</span>
              </span>
              ${district.isMonitoredHub ? '<span style="color: #10b981; font-size: 10px;">★</span>' : ''}
            </div>
            <div class="district-stats">
              <span>🌧 ${district.rainfall}mm</span>
              <span>💧 ${district.waterLevel}m</span>
              <span>🌱 ${district.soilMoisture}%</span>
            </div>
          </div>
        `;

        const icon = L.divIcon({
          html: cardHtml,
          className: 'ps-district-marker-wrapper',
          iconSize: [140, 50],
          iconAnchor: [70, 50],
        });

        const marker = L.marker([district.latitude, district.longitude], { icon });

        // Add rich click popup
        const popupContent = document.createElement('div');
        popupContent.style.padding = '8px';
        popupContent.style.minWidth = '210px';
        popupContent.style.fontFamily = 'var(--font-sans)';
        popupContent.innerHTML = `
          <div style="font-weight: 800; font-size: 14px; margin-bottom: 2px; color: #0f172a;">
            📍 ${district.name}
          </div>
          <div style="font-size: 11.5px; color: #64748b; margin-bottom: 8px;">
            ${currentState.name} • ${district.disasterType} Station
          </div>
          <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px; background: #f1f5f9; padding: 6px; border-radius: 6px; font-size: 11px; margin-bottom: 10px;">
            <div>🌧 <strong>${district.rainfall}mm</strong></div>
            <div>💧 <strong>${district.waterLevel}m</strong></div>
            <div>🌱 <strong>${district.soilMoisture}%</strong></div>
          </div>
          <button id="btn-enter-${district.id}" style="
            width: 100%;
            background: #059669;
            color: #ffffff;
            border: none;
            padding: 6px 12px;
            border-radius: 6px;
            font-size: 12px;
            font-weight: 700;
            cursor: pointer;
          ">
            Enter Station Dashboard ➔
          </button>
        `;

        marker.bindPopup(popupContent, {
          offset: [0, -45],
          className: 'ps-leaflet-district-popup',
        });

        marker.on('click', () => {
          setSelectedDistrict(district);
          setTimeout(() => {
            const enterBtn = document.getElementById(`btn-enter-${district.id}`);
            if (enterBtn) {
              enterBtn.onclick = () => {
                const locItem = getDistrictLocationItem(district);
                if (onSelectDistrict) {
                  onSelectDistrict(locItem);
                } else {
                  onOpenStateOverview(currentState, district.name);
                }
              };
            }
          }, 50);
        });

        marker.addTo(markersGroup);
      });
    }
  }, [mapLevel, activeStateCode, activeRegionFilter, markedDistricts, selectedDistrict, currentState, onSelectDistrict, onOpenStateOverview, handleDrillIntoState]);

  // Zoom back out to National Level
  const handleBackToIndiaMap = () => {
    setMapLevel('INDIA');
    setSelectedDistrict(null);
    setDistrictSearch('');

    if (leafletMapRef.current) {
      leafletMapRef.current.flyTo([22.8, 79.6], 5, {
        duration: 1.2,
      });
    }
  };

  // Select district from list or popup
  const handleSelectDistrict = (district: DistrictItem) => {
    setSelectedDistrict(district);
    if (leafletMapRef.current) {
      leafletMapRef.current.flyTo([district.latitude, district.longitude], 9, {
        duration: 0.8,
      });
    }

    const locItem = getDistrictLocationItem(district);
    if (onSelectDistrict) {
      onSelectDistrict(locItem);
    } else {
      onOpenStateOverview(currentState, district.name);
    }
  };

  return (
    <div style={{ width: '100%', marginTop: '16px' }}>
      {/* 1. TOP CONTROL BAR */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '12px',
          marginBottom: '14px',
        }}
      >
        {/* Navigation & Breadcrumb */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          {mapLevel === 'CITY' ? (
            <button
              type="button"
              className="ps-btn ps-btn-secondary"
              style={{
                fontSize: '13px',
                padding: '6px 14px',
                fontWeight: 700,
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                backgroundColor: 'var(--primary-emerald-light)',
                borderColor: 'var(--primary-emerald)',
                color: 'var(--primary-emerald)',
              }}
              onClick={handleBackToIndiaMap}
            >
              <span>←</span>
              <span>Back to All India Map</span>
            </button>
          ) : (
            <div
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                fontSize: '13px',
                fontWeight: 800,
                color: 'var(--primary-emerald)',
                textTransform: 'uppercase',
                letterSpacing: '0.06em',
              }}
            >
              <span>🇮🇳</span>
              <span>National Environmental Hazard Map of India</span>
            </div>
          )}

          {mapLevel === 'CITY' && (
            <div style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-primary)' }}>
              📍 {currentState.name}{' '}
              <span style={{ fontSize: '12px', fontWeight: 500, color: 'var(--text-muted)' }}>
                ({markedDistricts.length} Marked Stations)
              </span>
            </div>
          )}
        </div>

        {/* Tile Layer & State Switcher Controls */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
          {/* Tile Layer Switcher */}
          <div style={{ display: 'flex', gap: '4px', backgroundColor: 'var(--bg-card-subtle)', padding: '3px', borderRadius: 'var(--radius-md)' }}>
            {(Object.keys(TILE_LAYERS) as TileLayerKey[]).map((key) => (
              <button
                key={key}
                type="button"
                style={{
                  border: 'none',
                  background: activeTileLayer === key ? 'var(--primary-emerald)' : 'transparent',
                  color: activeTileLayer === key ? '#ffffff' : 'var(--text-secondary)',
                  padding: '5px 10px',
                  borderRadius: 'var(--radius-sm)',
                  fontSize: '11.5px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  transition: 'all 0.15s ease',
                }}
                onClick={() => setActiveTileLayer(key)}
              >
                {TILE_LAYERS[key].name}
              </button>
            ))}
          </div>

          {/* Quick Jump to Any State */}
          <select
            value={activeStateCode}
            onChange={(e) => {
              const st = INDIAN_STATES.find((s) => s.code === e.target.value);
              if (st) handleDrillIntoState(st);
            }}
            className="ps-search-input"
            style={{
              padding: '5px 12px',
              fontSize: '12px',
              fontWeight: 600,
              width: '175px',
              cursor: 'pointer',
            }}
            aria-label="Select State"
          >
            <option value="" disabled>
              Select State to Zoom...
            </option>
            {INDIAN_STATES.map((s) => (
              <option key={s.code} value={s.code}>
                {s.name} ({s.code})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Region Filter Bar (on National View) */}
      {mapLevel === 'INDIA' && (
        <div className="ps-quick-pills" style={{ marginBottom: '14px', justifyContent: 'center' }}>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)', alignSelf: 'center', marginRight: '4px' }}>
            Filter Region:
          </span>
          {['All', 'South', 'North', 'West', 'East', 'Central', 'Northeast'].map((reg) => (
            <button
              key={reg}
              type="button"
              className={`ps-quick-pill ${activeRegionFilter === reg ? 'active' : ''}`}
              style={activeRegionFilter === reg ? { backgroundColor: 'var(--primary-emerald)', color: '#fff', borderColor: 'var(--primary-emerald)' } : {}}
              onClick={() => setActiveRegionFilter(reg)}
            >
              {reg}
            </button>
          ))}
        </div>
      )}

      {/* 2. REAL AUTHENTIC GEOGRAPHICAL LEAFLET MAP */}
      <div className="ps-leaflet-map-wrapper">
        <div ref={mapContainerRef} className="ps-leaflet-map-element" />

        {/* Floating Helper Tip */}
        <div
          style={{
            position: 'absolute',
            bottom: '12px',
            left: '12px',
            backgroundColor: 'rgba(15, 23, 42, 0.88)',
            backdropFilter: 'blur(8px)',
            padding: '6px 14px',
            borderRadius: 'var(--radius-sm)',
            color: '#ffffff',
            fontSize: '12px',
            fontWeight: 600,
            border: '1px solid rgba(255,255,255,0.15)',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            zIndex: 1000,
            pointerEvents: 'none',
          }}
        >
          {mapLevel === 'INDIA' ? (
            <span>👆 Click any State badge to fly inside its city/district map with all marked sensor sites</span>
          ) : (
            <span>👆 Click any marked station card to view live sensor telemetry and open simulation</span>
          )}
        </div>
      </div>

      {/* 3. MARKED PLACES DIRECTORY (When on City/State Level) */}
      {mapLevel === 'CITY' && (
        <div style={{ marginTop: '20px', textAlign: 'left' }}>
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: '10px',
              marginBottom: '12px',
            }}
          >
            <div>
              <h3 style={{ fontSize: '16px', fontWeight: 800, color: 'var(--text-primary)', margin: 0 }}>
                📍 Marked Sensor Sites in {currentState.name} ({filteredDistricts.length}):
              </h3>
              <p style={{ fontSize: '12.5px', color: 'var(--text-muted)', margin: '2px 0 0 0' }}>
                Click any place below to zoom on the map and open its live PRE-SHIELD dashboard with custom simulation.
              </p>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <input
                type="text"
                placeholder={`Search ${currentState.name} districts...`}
                value={districtSearch}
                onChange={(e) => setDistrictSearch(e.target.value)}
                className="ps-search-input"
                style={{ padding: '6px 12px', fontSize: '12.5px', width: '220px' }}
              />
              {districtSearch && (
                <button
                  type="button"
                  style={{ fontSize: '12px', color: 'var(--text-muted)', cursor: 'pointer' }}
                  onClick={() => setDistrictSearch('')}
                >
                  Clear
                </button>
              )}
            </div>
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(230px, 1fr))',
              gap: '12px',
              maxHeight: '360px',
              overflowY: 'auto',
              paddingRight: '4px',
            }}
          >
            {filteredDistricts.map((district) => {
              const color = getRiskColor(district.risk);
              const isSelected = selectedDistrict?.id === district.id;

              return (
                <div
                  key={district.id}
                  style={{
                    backgroundColor: isSelected ? 'var(--primary-emerald-light)' : 'var(--bg-card-subtle)',
                    border: `1.5px solid ${isSelected ? 'var(--primary-emerald)' : district.risk !== 'SAFE' ? color : 'var(--border-subtle)'}`,
                    borderRadius: 'var(--radius-md)',
                    padding: '12px 14px',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    cursor: 'pointer',
                    transition: 'all 0.15s ease',
                  }}
                  onClick={() => handleSelectDistrict(district)}
                >
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '4px' }}>
                      <strong style={{ fontSize: '13.5px', color: 'var(--text-primary)' }}>
                        📍 {district.name}
                      </strong>
                      <span
                        className="ps-trend-pill"
                        style={{
                          backgroundColor: district.risk === 'SAFE' ? 'var(--risk-safe-bg)' : 'var(--risk-watch-bg)',
                          color: district.risk === 'SAFE' ? 'var(--risk-safe-text)' : 'var(--risk-watch-text)',
                          fontSize: '10.5px',
                          fontWeight: 700,
                        }}
                      >
                        {district.risk}
                      </span>
                    </div>

                    <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '8px' }}>
                      {district.statusText} • {district.disasterType}
                    </div>

                    <div
                      style={{
                        display: 'grid',
                        gridTemplateColumns: 'repeat(3, 1fr)',
                        gap: '6px',
                        backgroundColor: 'var(--bg-card)',
                        padding: '6px 8px',
                        borderRadius: 'var(--radius-sm)',
                        fontSize: '11px',
                      }}
                    >
                      <div>🌧 <strong>{district.rainfall}mm</strong></div>
                      <div>💧 <strong>{district.waterLevel}m</strong></div>
                      <div>🌱 <strong>{district.soilMoisture}%</strong></div>
                    </div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '10px' }}>
                    {district.isMonitoredHub ? (
                      <span style={{ fontSize: '10.5px', color: 'var(--primary-emerald)', fontWeight: 700 }}>
                        ★ Primary Station
                      </span>
                    ) : (
                      <span style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>
                        Field Sensor
                      </span>
                    )}
                    <span style={{ fontSize: '12px', color: 'var(--primary-emerald)', fontWeight: 700, marginLeft: 'auto' }}>
                      Enter Place ➔
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
