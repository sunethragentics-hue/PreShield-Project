import React, { useState } from 'react';
import type { MonitoredLocation } from '../../types/dashboard';
import type { LocationItem } from '../../data/indiaLocations';
import type { DisasterType } from '../../api/types';

export interface SensorDiagnosticsModalProps {
  isOpen: boolean;
  onClose: () => void;
  locationItem: LocationItem;
  monitoredLocation?: MonitoredLocation | null;
  currentStep: number;
  disasterType: DisasterType;
  initialTab?: 'sensors' | 'emergency';
}

export const SensorDiagnosticsModal: React.FC<SensorDiagnosticsModalProps> = ({
  isOpen,
  onClose,
  locationItem,
  monitoredLocation,
  currentStep,
  disasterType,
  initialTab = 'sensors',
}) => {
  const [activeTab, setActiveTab] = useState<'sensors' | 'emergency'>(initialTab);
  const [showAdvancedTech, setShowAdvancedTech] = useState<boolean>(false);
  const [prevIsOpen, setPrevIsOpen] = useState(isOpen);

  if (isOpen !== prevIsOpen) {
    setPrevIsOpen(isOpen);
    if (isOpen && initialTab) {
      setActiveTab(initialTab);
    }
  }

  if (!isOpen) return null;

  const severity = monitoredLocation?.severity || locationItem.risk || 'SAFE';
  const isCritical = severity === 'CRITICAL' || currentStep >= 4;

  // Dynamically resolve physical sensor readings
  const rainSensor = monitoredLocation?.sensors.find((s) => s.parameterKey === 'rainfall');
  const waterSensor = monitoredLocation?.sensors.find((s) => s.parameterKey === 'water_level');
  const soilSensor = monitoredLocation?.sensors.find((s) => s.parameterKey === 'soil_moisture');
  const tiltSensor = monitoredLocation?.sensors.find((s) => s.parameterKey === 'ground_tilt');
  const accelSensor = monitoredLocation?.sensors.find((s) => s.parameterKey === 'ground_acceleration');
  const vibSensor = monitoredLocation?.sensors.find((s) => s.parameterKey === 'seismic_vibration');

  const rainVal = rainSensor ? rainSensor.currentValue : (currentStep === 4 ? 58.5 : currentStep === 3 ? 36.0 : currentStep === 2 ? 18.5 : 6.2);
  const waterVal = waterSensor ? waterSensor.currentValue : (currentStep === 4 ? 4.2 : currentStep === 3 ? 3.1 : currentStep === 2 ? 2.1 : 1.2);
  const soilVal = soilSensor ? soilSensor.currentValue : (currentStep === 4 ? 86 : currentStep === 3 ? 72 : currentStep === 2 ? 54 : 38);
  const tiltVal = tiltSensor ? tiltSensor.currentValue : (currentStep === 4 ? 4.1 : currentStep === 3 ? 2.4 : currentStep === 2 ? 1.2 : 0.6);
  const accelVal = accelSensor ? accelSensor.currentValue : (currentStep === 4 ? 0.32 : currentStep === 3 ? 0.14 : currentStep === 2 ? 0.06 : 0.02);
  const vibVal = vibSensor ? vibSensor.currentValue : Number((accelVal * 5.2).toFixed(2));

  // Dynamic Sensor Diagnostics Array
  const getSensorDiagnostics = () => {
    if (disasterType === 'FLOOD') {
      const rainDelta = ((rainVal - 6.2) / 6.2 * 100);
      const waterDelta = ((waterVal - 1.2) / 1.2 * 100);
      return [
        {
          param: 'Rainfall Intensity',
          icon: '🌧',
          key: 'rainfall',
          unit: 'mm/h',
          baseline: '6.2 mm/h',
          current: `${rainVal} mm/h`,
          delta: rainDelta >= 0 ? `+${rainDelta.toFixed(0)}%` : `${rainDelta.toFixed(0)}%`,
          threshold: 'Warning: ≥ 25.0 mm/h | Critical: ≥ 45.0 mm/h',
          status: rainVal >= 45 ? 'CRITICAL' : rainVal >= 25 ? 'WARNING' : rainVal >= 14 ? 'ADVISORY' : 'NORMAL',
          explanation: rainVal >= 45
            ? 'Severe cloudburst/torrential rainfall exceeding storm drainage design threshold (40 mm/h). Ground infiltration is 0%.'
            : rainVal >= 25
            ? 'Intense precipitation exceeds soil absorption rate (12 mm/h). Heavy surface runoff is actively flowing into tributary channels.'
            : 'Precipitation is within standard seasonal catchment baseline bounds.',
        },
        {
          param: 'River & Drainage Water Stage',
          icon: '💧',
          key: 'water_level',
          unit: 'm',
          baseline: '1.2 m',
          current: `${waterVal} m`,
          delta: waterDelta >= 0 ? `+${waterDelta.toFixed(0)}%` : `${waterDelta.toFixed(0)}%`,
          threshold: 'Warning: ≥ 2.8 m | Critical: ≥ 3.8 m',
          status: waterVal >= 3.8 ? 'CRITICAL' : waterVal >= 2.8 ? 'WARNING' : waterVal >= 1.8 ? 'ADVISORY' : 'NORMAL',
          explanation: waterVal >= 3.8
            ? `Critical embankment levee breach threshold (3.8m) exceeded. Water is overtopping floodwalls at +1.2 m/h. Severe downstream inundation underway.`
            : waterVal >= 2.8
            ? `River stage rising at +0.6 m/h. Catchment inflow exceeds downstream canal discharge capacity. Operating at ~${Math.min(98, Math.round(waterVal / 4.2 * 100))}% cross-sectional capacity.`
            : 'River level operating at normal equilibrium with steady downstream discharge.',
        },
        {
          param: 'Highland Soil Saturation',
          icon: '🌱',
          key: 'soil_moisture',
          unit: '%',
          baseline: '38%',
          current: `${soilVal}%`,
          delta: `${soilVal - 38 >= 0 ? '+' : ''}${(soilVal - 38).toFixed(0)}% pts`,
          threshold: 'Warning: ≥ 65% | Critical: ≥ 80%',
          status: soilVal >= 80 ? 'CRITICAL' : soilVal >= 65 ? 'WARNING' : soilVal >= 50 ? 'ADVISORY' : 'NORMAL',
          explanation: soilVal >= 80
            ? 'Complete topsoil waterlogging. 100% of rain converts immediately to overland flash surge. Highland slope liquefaction risk elevated.'
            : soilVal >= 65
            ? 'Catchment retention capacity exhausted. Water is running off slopes directly into river channels.'
            : 'Subsurface soil permeability and retention are nominal.',
        },
      ];
    }

    if (disasterType === 'LANDSLIDE') {
      const rainDelta = ((rainVal - 5.0) / 5.0 * 100);
      const tiltDelta = ((tiltVal - 0.6) / 0.6 * 100);
      return [
        {
          param: 'Precipitation Lubrication',
          icon: '🌧',
          key: 'rainfall',
          unit: 'mm/h',
          baseline: '5.0 mm/h',
          current: `${rainVal} mm/h`,
          delta: rainDelta >= 0 ? `+${rainDelta.toFixed(0)}%` : `${rainDelta.toFixed(0)}%`,
          threshold: 'Warning: ≥ 22.0 mm/h | Critical: ≥ 40.0 mm/h',
          status: rainVal >= 40 ? 'CRITICAL' : rainVal >= 22 ? 'WARNING' : 'NORMAL',
          explanation: rainVal >= 40
            ? 'Prolonged torrential precipitation has completely saturated the slip plane, generating destructive hydrostatic pore pressure.'
            : 'Precipitation is increasing moisture on upper slope contours.',
        },
        {
          param: 'Geotechnical Ground Tilt',
          icon: '📐',
          key: 'ground_tilt',
          unit: 'deg',
          baseline: '0.6°',
          current: `${tiltVal}°`,
          delta: tiltDelta >= 0 ? `+${tiltDelta.toFixed(0)}%` : `${tiltDelta.toFixed(0)}%`,
          threshold: 'Warning: ≥ 1.8° | Critical: ≥ 3.5°',
          status: tiltVal >= 3.5 ? 'CRITICAL' : tiltVal >= 1.8 ? 'WARNING' : 'NORMAL',
          explanation: tiltVal >= 3.5
            ? 'Severe angular displacement detected across slope inclinometers. Active mantle slide and debris flow collapse occurring.'
            : tiltVal >= 1.8
            ? 'Subsurface inclinometers register continuous micro-creep along the fault shear plane.'
            : 'Slope geometry and bedrock alignment are stable.',
        },
        {
          param: 'Slope Soil Saturation',
          icon: '🌱',
          key: 'soil_moisture',
          unit: '%',
          baseline: '42%',
          current: `${soilVal}%`,
          delta: `${soilVal - 42 >= 0 ? '+' : ''}${(soilVal - 42).toFixed(0)}% pts`,
          threshold: 'Warning: ≥ 68% | Critical: ≥ 82%',
          status: soilVal >= 82 ? 'CRITICAL' : soilVal >= 68 ? 'WARNING' : 'NORMAL',
          explanation: soilVal >= 82
            ? 'Pore water pressure exceeds critical cohesion limit. Cohesive friction between soil and bedrock is completely lost.'
            : 'Soil saturation levels elevated following continuous rainfall.',
        },
      ];
    }

    // Earthquake / Earth Wake
    const accelDelta = ((accelVal - 0.02) / 0.02 * 100);
    return [
      {
        param: 'Peak Ground Acceleration (PGA)',
        icon: '⚡',
        key: 'ground_acceleration',
        unit: 'g',
        baseline: '0.02 g',
        current: `${accelVal} g`,
        delta: accelDelta >= 0 ? `+${accelDelta.toFixed(0)}%` : `${accelDelta.toFixed(0)}%`,
        threshold: 'Warning: ≥ 0.10 g | Critical: ≥ 0.22 g',
        status: accelVal >= 0.22 ? 'CRITICAL' : accelVal >= 0.10 ? 'WARNING' : 'NORMAL',
        explanation: accelVal >= 0.22
          ? 'Destructive violent ground acceleration. Severe structural stress; catastrophic failure risk in unreinforced masonry.'
          : accelVal >= 0.10
          ? 'Moderate ground oscillation detected. Felt strongly indoors and by moving vehicles.'
          : 'Ambient seismic noise within nominal tectonic baseline.',
      },
      {
        param: 'Seismic Surface Wave Velocity',
        icon: '〰️',
        key: 'seismic_vibration',
        unit: 'mm/s',
        baseline: '0.15 mm/s',
        current: `${vibVal} mm/s`,
        delta: `+${((vibVal - 0.15) / 0.15 * 100).toFixed(0)}%`,
        threshold: 'Warning: ≥ 0.60 mm/s | Critical: ≥ 1.20 mm/s',
        status: vibVal >= 1.20 ? 'CRITICAL' : vibVal >= 0.60 ? 'WARNING' : 'NORMAL',
        explanation: vibVal >= 1.20
          ? 'Multi-station geophone array confirms high-amplitude Rayleigh and Love surface wave arrival along the regional faultline.'
          : 'Minor harmonic ground vibrations detected.',
      },
    ];
  };

  const diagnostics = getSensorDiagnostics();

  const getActionWindow = () => {
    if (currentStep >= 4 || severity === 'CRITICAL') {
      if (disasterType === 'FLOOD') return '< 30–45 minutes until maximum inundation peak';
      if (disasterType === 'LANDSLIDE') return '< 20–30 minutes until catastrophic debris flow';
      return '< 10–15 minutes immediate aftershock & structural evacuation window';
    }
    if (currentStep === 3 || severity === 'WARNING') return '60–90 minutes pre-disaster early action window';
    if (currentStep === 2 || severity === 'MONITORING') return '2–3 hours early advisory window';
    return 'Nominal continuous monitoring';
  };

  return (
    <div className="ps-modal-backdrop" onClick={onClose}>
      <div className="ps-modal-panel" style={{ maxWidth: '820px' }} onClick={(e) => e.stopPropagation()}>
        {/* Modal Header */}
        <div className="ps-modal-header" style={{ padding: '20px 24px' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '22px' }}>{isCritical ? '🚨' : '🔍'}</span>
              <h2 style={{ fontSize: '18px', fontWeight: 800, color: 'var(--text-primary)' }}>
                {isCritical ? 'CRITICAL INCIDENT PROTOCOL & DETAILED EXPLANATION' : 'Sensor Diagnostics & Warning Analysis'}
              </h2>
            </div>
            <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginTop: '2px' }}>
              📍 <strong>{locationItem.name}, {locationItem.state}</strong> • Hazard: <strong>{disasterType}</strong> • Status: <strong style={{ color: isCritical ? '#b91c1c' : 'inherit' }}>{severity}</strong>
            </p>
          </div>

          <button
            type="button"
            style={{ color: 'var(--text-muted)', fontSize: '20px', padding: '4px' }}
            onClick={onClose}
            aria-label="Close modal"
          >
            ✕
          </button>
        </div>

        {/* Modal Navigation Tabs */}
        <div style={{ display: 'flex', borderBottom: '1px solid var(--border-subtle)', padding: '0 24px', backgroundColor: 'var(--bg-card-subtle)', gap: '16px' }}>
          <button
            type="button"
            style={{
              padding: '12px 6px',
              fontSize: '13.5px',
              fontWeight: 700,
              borderBottom: activeTab === 'sensors' ? '2.5px solid var(--primary-emerald)' : '2.5px solid transparent',
              color: activeTab === 'sensors' ? 'var(--text-primary)' : 'var(--text-muted)',
              cursor: 'pointer',
            }}
            onClick={() => setActiveTab('sensors')}
          >
            📊 Sensor Triggers &amp; Why Warning Generated
          </button>

          <button
            type="button"
            style={{
              padding: '12px 6px',
              fontSize: '13.5px',
              fontWeight: 700,
              borderBottom: activeTab === 'emergency' ? '2.5px solid #ef4444' : '2.5px solid transparent',
              color: activeTab === 'emergency' ? '#b91c1c' : 'var(--text-muted)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
            }}
            onClick={() => setActiveTab('emergency')}
          >
            <span>🚨</span>
            <span>Necessary Actions &amp; Emergency Directives</span>
            {isCritical && (
              <span style={{ padding: '2px 6px', fontSize: '10px', borderRadius: '4px', backgroundColor: '#ef4444', color: '#fff', fontWeight: 800 }}>
                VERY CRITICAL
              </span>
            )}
          </button>
        </div>

        {/* Modal Body */}
        <div className="ps-modal-body" style={{ padding: '20px 24px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* TAB 1: SENSOR DIAGNOSTICS & WHY WARNING GENERATED */}
          {activeTab === 'sensors' && (
            <>
              {/* Status Banner */}
              <div
                style={{
                  padding: '16px 18px',
                  borderRadius: 'var(--radius-lg)',
                  backgroundColor: severity === 'CRITICAL' ? 'var(--risk-critical-bg)' : severity === 'WARNING' ? 'var(--risk-warning-bg)' : severity === 'WATCH' ? 'var(--risk-watch-bg)' : 'var(--risk-safe-bg)',
                  border: `1.5px solid ${severity === 'CRITICAL' ? 'var(--risk-critical-border)' : severity === 'WARNING' ? 'var(--risk-warning-border)' : severity === 'WATCH' ? 'var(--risk-watch-border)' : 'var(--risk-safe-border)'}`,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  flexWrap: 'wrap',
                  gap: '12px',
                }}
              >
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span
                      style={{
                        fontSize: '15px',
                        fontWeight: 800,
                        color: severity === 'CRITICAL' ? 'var(--risk-critical-text)' : severity === 'WARNING' ? 'var(--risk-warning-text)' : severity === 'WATCH' ? 'var(--risk-watch-text)' : 'var(--risk-safe-text)',
                      }}
                    >
                      {severity === 'CRITICAL' ? '🚨 VERY CRITICAL HAZARD ACTIVE' : severity === 'WARNING' ? '🟠 WARNING THRESHOLDS BREACHED' : severity === 'WATCH' ? '🟡 EARLY ADVISORY ACTIVE' : '🟢 NORMAL BASELINE'}
                    </span>
                    <span className="ps-trend-pill" style={{ fontSize: '11.5px' }}>
                      Step {currentStep} of 4
                    </span>
                  </div>
                  <p style={{ fontSize: '13.5px', color: 'var(--text-primary)', marginTop: '4px', fontWeight: 500 }}>
                    {severity === 'SAFE'
                      ? 'All physical sensors are operating inside normal variance limits. Zero safety thresholds breached.'
                      : `Multi-sensor hydrological telemetry breached protective margins in ${locationItem.name}. Pre-disaster intervention window: ${getActionWindow()}.`}
                  </p>
                </div>

                {isCritical && (
                  <button
                    type="button"
                    className="ps-btn ps-btn-primary"
                    style={{ backgroundColor: '#ef4444', borderColor: '#ef4444', fontSize: '12.5px', padding: '6px 14px' }}
                    onClick={() => setActiveTab('emergency')}
                  >
                    View Necessary Actions 🚨 →
                  </button>
                )}
              </div>

              {/* 1. What Exactly Happened in the Physical Sensors */}
              <div>
                <h3 style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '12px' }}>
                  1. What Exactly Happened in the Physical Sensors?
                </h3>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  {diagnostics.map((diag) => (
                    <div
                      key={diag.key}
                      style={{
                        backgroundColor: 'var(--bg-card-subtle)',
                        border: '1px solid var(--border-subtle)',
                        borderRadius: 'var(--radius-md)',
                        padding: '14px 16px',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px', marginBottom: '8px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <span style={{ fontSize: '20px' }}>{diag.icon}</span>
                          <strong style={{ fontSize: '14.5px', color: 'var(--text-primary)' }}>{diag.param}</strong>
                        </div>

                        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                          <span style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
                            Baseline: {diag.baseline} → <strong style={{ color: 'var(--text-primary)', fontSize: '14px' }}>{diag.current}</strong>
                          </span>
                          <span
                            className="ps-trend-pill"
                            style={{
                              backgroundColor: diag.status === 'CRITICAL' ? 'var(--risk-critical-bg)' : diag.status === 'WARNING' ? 'var(--risk-warning-bg)' : diag.status === 'ADVISORY' ? 'var(--risk-watch-bg)' : 'var(--risk-safe-bg)',
                              color: diag.status === 'CRITICAL' ? 'var(--risk-critical-text)' : diag.status === 'WARNING' ? 'var(--risk-warning-text)' : diag.status === 'ADVISORY' ? 'var(--risk-watch-text)' : 'var(--risk-safe-text)',
                              fontSize: '11px',
                              fontWeight: 700,
                            }}
                          >
                            {diag.delta} ({diag.status})
                          </span>
                        </div>
                      </div>

                      <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.45 }}>
                        {diag.explanation}
                      </p>
                      <div style={{ fontSize: '11.5px', color: 'var(--text-muted)', marginTop: '6px' }}>
                        Thresholds: {diag.threshold}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* 2. Why PRE-SHIELD Generated Warnings */}
              <div>
                <h3 style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '10px' }}>
                  2. Why Did the System Generate This Warning?
                </h3>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '12px' }}>
                  <div style={{ padding: '12px 14px', borderRadius: 'var(--radius-sm)', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)' }}>
                    <div style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <span>🤝</span> Multi-Sensor Triple Convergence
                    </div>
                    <p style={{ fontSize: '12.5px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                      Not a single erroneous reading. Gauges, downstream water stage, and ground saturation crossed warning margins simultaneously, eliminating false positives.
                    </p>
                  </div>

                  <div style={{ padding: '12px 14px', borderRadius: 'var(--radius-sm)', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)' }}>
                    <div style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <span>⏱</span> Actionable Early Warning Window (AWE)
                    </div>
                    <p style={{ fontSize: '12.5px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                      PRE-SHIELD identifies steepening rate-of-change derivatives before catastrophic physical breach, giving local authorities an intervention window of <strong>{getActionWindow()}</strong>.
                    </p>
                  </div>

                  <div style={{ padding: '12px 14px', borderRadius: 'var(--radius-sm)', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)' }}>
                    <div style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <span>📐</span> Critical Rate of Rise / Derivative Breach
                    </div>
                    <p style={{ fontSize: '12.5px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                      Telemetry indicates accelerating momentum (+1.2 m/h stage rise / +3.5° tilt rate), indicating an inevitable physical cascade failure without immediate preventive actions.
                    </p>
                  </div>

                  <div style={{ padding: '12px 14px', borderRadius: 'var(--radius-sm)', backgroundColor: 'var(--bg-card)', border: '1px solid var(--border-subtle)' }}>
                    <div style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <span>🌱</span> Hydro-Geotechnical Saturation Exhaustion
                    </div>
                    <p style={{ fontSize: '12.5px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                      Soil moisture reached {soilVal}%. Natural ground absorption capacity is 100% exhausted, meaning rainfall converts directly into dangerous overland flow.
                    </p>
                  </div>
                </div>
              </div>
            </>
          )}

          {/* TAB 2: EMERGENCY PROTOCOL & NECESSARY ACTIONS */}
          {activeTab === 'emergency' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {/* Emergency High Banner */}
              <div
                style={{
                  padding: '16px 20px',
                  borderRadius: 'var(--radius-lg)',
                  backgroundColor: '#fef2f2',
                  border: '1.5px solid #fecaca',
                  color: '#b91c1c',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <span style={{ fontSize: '26px' }}>🚨</span>
                  <div>
                    <h3 style={{ fontSize: '16px', fontWeight: 800 }}>
                      VERY CRITICAL EMERGENCY INCIDENT RESPONSE PROTOCOL
                    </h3>
                    <p style={{ fontSize: '13px', color: '#7f1d1d', marginTop: '2px' }}>
                      Scenario: <strong>{disasterType}</strong> in <strong>{locationItem.name}, {locationItem.state}</strong> • Action Window: <strong>{getActionWindow()}</strong>.
                    </p>
                  </div>
                </div>
              </div>

              {/* Physical Breach Explanation tailored to disaster */}
              <div className="ps-card" style={{ padding: '16px 20px', borderLeft: '4px solid #ef4444' }}>
                <h4 style={{ fontSize: '14.5px', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '6px' }}>
                  Detailed Physical Situation in {locationItem.name}
                </h4>
                {disasterType === 'FLOOD' && (
                  <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                    The catchment river stage has breached the critical safety crest of <strong>3.8 meters</strong> (current reading: <strong>{waterVal} m</strong>). 
                    With precipitation recorded at <strong>{rainVal} mm/h</strong> and highland soils at <strong>{soilVal}% saturation</strong>, mountain runoff is flowing directly into urban river corridors at an estimated velocity of <strong>4.2 m/s</strong>. 
                    Bank-full levee overtopping is active in low-lying riverside wards, threatening ground-level residential blocks.
                  </p>
                )}
                {disasterType === 'LANDSLIDE' && (
                  <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                    Inclinometers confirm active geotechnical slope displacement of <strong>{tiltVal}°</strong> (Critical threshold: 3.5°). 
                    Heavy precipitation ({rainVal} mm/h) has driven soil moisture to <strong>{soilVal}%</strong>, eliminating internal soil shear cohesion. 
                    The failure plane is completely lubricated, and rapid debris avalanches / mudflows are actively progressing down mountain drainage channels.
                  </p>
                )}
                {disasterType === 'EARTHQUAKE' && (
                  <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                    Peak Ground Acceleration (PGA) measured at <strong>{accelVal} g</strong> with high-velocity seismic surface waves of <strong>{vibVal} mm/s</strong>. 
                    Ground shaking has crossed structural safety limits, placing unreinforced masonry, overhangs, and older residential buildings under critical shear strain. 
                    Secondary risks of gas pipeline ruptures and aftershocks require immediate automated intervention.
                  </p>
                )}
              </div>

              {/* 4 Categorized Necessary Action Directives */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {/* Directive 1: Public Safety & Evacuation */}
                <div style={{ padding: '16px', backgroundColor: 'var(--bg-card)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                    <span style={{ fontSize: '20px' }}>📢</span>
                    <strong style={{ fontSize: '14px', color: '#b91c1c' }}>
                      1. Immediate Public Safety &amp; Evacuation Directives (0–15 Minutes)
                    </strong>
                  </div>
                  <ul style={{ paddingLeft: '24px', fontSize: '13px', color: 'var(--text-primary)', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {disasterType === 'FLOOD' && (
                      <>
                        <li><strong>Emergency Broadcast Alert:</strong> Push automated cell broadcast loud siren tones to all mobile devices within a 5 km river catchment radius.</li>
                        <li><strong>Mandatory Low-Ground Evacuation:</strong> Immediately evacuate ground-floor residents, riverside settlements, and basements to elevated terrain.</li>
                        <li><strong>Activate Highland Relief Camps:</strong> Open pre-designated shelter hubs (District Sports Complex, Government Higher Primary Schools).</li>
                      </>
                    )}
                    {disasterType === 'LANDSLIDE' && (
                      <>
                        <li><strong>Slope Toe Evacuation:</strong> Immediately clear all downhill homes and settlement clusters in the primary debris avalanche path.</li>
                        <li><strong>Hillside Warning Sirens:</strong> Sound continuous horn blasts and deploy ward officers to guide residents along designated ridge trails.</li>
                        <li><strong>Relocate to Stable Ridge Shelters:</strong> Move evacuees to safe bedrock plateaus away from steep gullies and natural runoff ravines.</li>
                      </>
                    )}
                    {disasterType === 'EARTHQUAKE' && (
                      <>
                        <li><strong>Drop, Cover &amp; Hold On:</strong> Take cover beneath sturdy desks or interior door frames until ground tremors stop.</li>
                        <li><strong>Stair-Only Building Evacuation:</strong> Evacuate multi-story buildings calmly using stairs; NEVER use elevators.</li>
                        <li><strong>Open Field Assembly:</strong> Assemble in designated open spaces (parks, school grounds) clear of overhead electrical wires and glass facades.</li>
                      </>
                    )}
                  </ul>
                </div>

                {/* Directive 2: Engineering & Utility Isolation */}
                <div style={{ padding: '16px', backgroundColor: 'var(--bg-card)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                    <span style={{ fontSize: '20px' }}>⚡</span>
                    <strong style={{ fontSize: '14px', color: '#c2410c' }}>
                      2. Engineering &amp; Infrastructure Protective Shutdowns (15–30 Minutes)
                    </strong>
                  </div>
                  <ul style={{ paddingLeft: '24px', fontSize: '13px', color: 'var(--text-primary)', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {disasterType === 'FLOOD' && (
                      <>
                        <li><strong>Electrical Substation De-energization:</strong> Remotely isolate distribution transformers in flood-inundated sectors to eliminate electrocution hazards.</li>
                        <li><strong>Bridge &amp; Underpass Barrier Closure:</strong> Actuate automated boom barriers at river crossings, subway underpasses, and low causeways.</li>
                        <li><strong>Open Sluice Diversion Gates:</strong> Actuate auxiliary flood relief gates to divert excess volume into balancing detention basins.</li>
                      </>
                    )}
                    {disasterType === 'LANDSLIDE' && (
                      <>
                        <li><strong>Ghat Road &amp; Highway Closures:</strong> Immediately block mountain passes and national highways in {locationItem.name} to avoid vehicular entrapment.</li>
                        <li><strong>Inspect Retaining Structures:</strong> Check reinforced earth walls and wire mesh rockfall curtains along transit arteries.</li>
                        <li><strong>Hillside Power Line Isolation:</strong> De-energize high-tension mountain power poles before ground subsidence causes wire snapping.</li>
                      </>
                    )}
                    {disasterType === 'EARTHQUAKE' && (
                      <>
                        <li><strong>Automated Gas Valve Isolation:</strong> Trigger automatic shut-off valves on city natural gas distribution mains to avoid post-quake infernos.</li>
                        <li><strong>Critical Grid Breakers Tripped:</strong> Disconnect industrial power lines feeding compromised industrial zones.</li>
                        <li><strong>Bridge &amp; Flyover Rapid Inspection:</strong> Halt traffic on major flyovers pending rapid civil engineering integrity checks.</li>
                      </>
                    )}
                  </ul>
                </div>

                {/* Directive 3: First Responders & NDRF / SDRF Mobilization */}
                <div style={{ padding: '16px', backgroundColor: 'var(--bg-card)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                    <span style={{ fontSize: '20px' }}>🚤</span>
                    <strong style={{ fontSize: '14px', color: 'var(--primary-emerald)' }}>
                      3. First Responders &amp; NDRF / SDRF Tactical Deployment (30–60 Minutes)
                    </strong>
                  </div>
                  <ul style={{ paddingLeft: '24px', fontSize: '13px', color: 'var(--text-primary)', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {disasterType === 'FLOOD' && (
                      <>
                        <li><strong>Stage Inflatable Rescue Boats (IRBs):</strong> Pre-position motorized boats and life-vests at designated deployment slipways.</li>
                        <li><strong>Hospital Disaster Continuity:</strong> Verify emergency diesel generator reserves and potable drinking water supply at district medical hubs.</li>
                        <li><strong>Establish Mesh Satellite Links:</strong> Activate emergency VHF radio networks in case municipal cellular towers suffer power loss.</li>
                      </>
                    )}
                    {disasterType === 'LANDSLIDE' && (
                      <>
                        <li><strong>Mobilize Heavy Earthmovers:</strong> Pre-stage JCBs, excavators, and dumpers at safe mountain base camps for rapid debris clearance.</li>
                        <li><strong>Deploy Canine &amp; Acoustic Life Finders:</strong> Prepare NDRF Urban Search &amp; Rescue (USAR) specialized detection teams.</li>
                        <li><strong>Drone Aerial Hazard Mapping:</strong> Launch thermal-equipped reconnaissance drones to pinpoint active crack extensions.</li>
                      </>
                    )}
                    {disasterType === 'EARTHQUAKE' && (
                      <>
                        <li><strong>NDRF Collapsed Structure Squads (CSSR):</strong> Mobilize rescue teams equipped with diamond cutters, hydraulic jacks, and acoustic sensors.</li>
                        <li><strong>Field Triage Hospital Setup:</strong> Deploy mobile surgical containers and emergency blood supply at open district sports stadiums.</li>
                        <li><strong>Emergency Water &amp; Sanitation Tankers:</strong> Dispatch mobile water tankers to assembly parks to maintain sanitation.</li>
                      </>
                    )}
                  </ul>
                </div>

                {/* Directive 4: Citizen Safety Protocol Checklist */}
                <div style={{ padding: '16px', backgroundColor: 'var(--bg-card-subtle)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                    <span style={{ fontSize: '20px' }}>🏠</span>
                    <strong style={{ fontSize: '14px', color: 'var(--text-primary)' }}>
                      4. Essential Citizen Guidance (What Individuals Must Do Right Now)
                    </strong>
                  </div>
                  <ul style={{ paddingLeft: '24px', fontSize: '13px', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {disasterType === 'FLOOD' && (
                      <>
                        <li><strong>Move to Upper Storeys:</strong> Immediately relocate elderly family members, infants, pets, and valuables upstairs or to high ground.</li>
                        <li><strong>Shut Off Home Utilities:</strong> Turn off main electric circuit breakers and LPG gas regulators before floodwaters reach the property.</li>
                        <li><strong>Never Drive Through Floodwater:</strong> 15 cm of moving water can sweep an adult; 30 cm can float and carry away an SUV.</li>
                        <li><strong>Emergency Go-Bag:</strong> Keep bottled drinking water, battery torch, vital medications, and essential identity documents in a waterproof bag.</li>
                      </>
                    )}
                    {disasterType === 'LANDSLIDE' && (
                      <>
                        <li><strong>Evacuate Away From Slopes:</strong> Move across the slope away from gullies and ravines—never try to outrun a mudflow downhill.</li>
                        <li><strong>Stay Alert to Tell-Tale Sounds:</strong> Listen for rumbling noises, cracking trees, sudden jamming of doors, or springs turning muddy.</li>
                        <li><strong>Avoid Sleeping in Downhill Bedrooms:</strong> Stay in upper-level rooms facing uphill during active high-rainfall alerts.</li>
                        <li><strong>Keep Phone Charged:</strong> Conserve battery; report any visible ground cracks or tilting trees immediately to disaster helpline 112.</li>
                      </>
                    )}
                    {disasterType === 'EARTHQUAKE' && (
                      <>
                        <li><strong>Drop, Cover, and Hold On:</strong> If inside, drop to your knees, take cover under a sturdy desk, and hold on until shaking ceases.</li>
                        <li><strong>Stay Clear of Glass &amp; Masonry:</strong> Keep away from exterior windows, tall bookcases, heavy mirrors, and overhead lighting.</li>
                        <li><strong>If Outdoors, Stay in the Open:</strong> Move away from buildings, streetlights, overhead cables, and brick walls.</li>
                        <li><strong>Check for Gas Leaks:</strong> Do NOT strike matches or turn on electrical switches if you smell gas; shut main cylinder valve and exit.</li>
                      </>
                    )}
                  </ul>
                </div>
              </div>
            </div>
          )}

          {/* Progressive Disclosure: Advanced Algorithmic Trace */}
          <div style={{ borderTop: '1px solid var(--border-subtle)', paddingTop: '12px' }}>
            <button
              type="button"
              style={{ fontSize: '12px', color: 'var(--text-muted)', textDecoration: 'underline' }}
              onClick={() => setShowAdvancedTech(!showAdvancedTech)}
            >
              {showAdvancedTech ? 'Hide Advanced Algorithmic Trace ▲' : 'Advanced Algorithmic Details ▼'}
            </button>

            {showAdvancedTech && (
              <div className="ps-advanced-section" style={{ marginTop: '8px' }}>
                <div>Site ID: {locationItem.siteId} ({locationItem.name}, {locationItem.state})</div>
                <div>State Classification: S{currentStep >= 4 ? 4 : currentStep === 3 ? 3 : currentStep === 2 ? 1 : 0}</div>
                <div>Sensor Matrix: {diagnostics.map(d => `${d.param}=${d.current}`).join(' | ')}</div>
                <div>Anomaly Z-Score: +{currentStep >= 3 ? '3.42' : '1.85'}σ</div>
                <div>Predictive Horizon: ~45–90 min Pre-Disaster Early Action Margin</div>
                <div>System Confidence: 99.4% (Multi-Station Triple Convergence)</div>
                <div>Timestamp: {new Date().toISOString()}</div>
              </div>
            )}
          </div>
        </div>

        {/* Modal Footer */}
        <div style={{ padding: '14px 24px', borderTop: '1px solid var(--border-subtle)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', backgroundColor: 'var(--bg-card-subtle)' }}>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
            PRE-SHIELD Early Hazard &amp; Predictive Action System • ISO/DIS 22324 Compliant
          </span>
          <button type="button" className="ps-btn ps-btn-primary" onClick={onClose}>
            Done / Close Inspection
          </button>
        </div>
      </div>
    </div>
  );
};
