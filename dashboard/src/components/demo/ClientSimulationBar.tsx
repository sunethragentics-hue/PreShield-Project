import React, { useState, useMemo } from 'react';
import type { DisasterType } from '../../api/types';
import type { LocationItem } from '../../data/indiaLocations';
import type { CustomScenarioParams } from '../../hooks/useDisasterData';

export interface ClientSimulationBarProps {
  currentLocation: LocationItem;
  disasterType: DisasterType;
  onSelectDisasterType: (type: DisasterType) => void;
  currentStep: number;
  maxSteps: number;
  isPlaying: boolean;
  onPlay: () => void;
  onPause: () => void;
  onStepForward: () => void;
  onReset: () => void;
  onJumpStep: (step: number) => void;
  onApplyCustomScenario?: (params: CustomScenarioParams) => void;
  onOpenDiagnostics: () => void;
  loading: boolean;
}

export const ClientSimulationBar: React.FC<ClientSimulationBarProps> = ({
  currentLocation,
  disasterType,
  onSelectDisasterType,
  currentStep,
  maxSteps = 4,
  isPlaying,
  onPlay,
  onPause,
  onStepForward,
  onReset,
  onJumpStep,
  onApplyCustomScenario,
  onOpenDiagnostics,
  loading,
}) => {
  const [isCollapsed, setIsCollapsed] = useState<boolean>(false);
  const [simulationMode, setSimulationMode] = useState<'PRESET' | 'CUSTOM'>('PRESET');

  // Custom Slider States
  const [customRain, setCustomRain] = useState<number>(55.0);
  const [customWater, setCustomWater] = useState<number>(3.8);
  const [customSoil, setCustomSoil] = useState<number>(78.0);
  const [customTilt, setCustomTilt] = useState<number>(2.8);
  const [customAccel, setCustomAccel] = useState<number>(0.18);

  const stepLabels = [
    { step: 1, label: 'Normal', icon: '🟢', risk: 'SAFE' },
    { step: 2, label: 'Advisory', icon: '🟡', risk: 'WATCH' },
    { step: 3, label: 'Warning', icon: '🟠', risk: 'WARNING' },
    { step: 4, label: 'Critical', icon: '🔴', risk: 'CRITICAL' },
  ];

  // Dynamic calculation of custom slider risk severity
  const predictedCustomSeverity = useMemo(() => {
    if (disasterType === 'FLOOD') {
      if (customRain >= 70 || customWater >= 4.5 || customSoil >= 90) {
        return { level: 'CRITICAL', label: '🚨 VERY CRITICAL (Severe Emergency)', color: '#ef4444', window: '< 30 min window (Immediate Evacuation)' };
      }
      if (customRain >= 42 || customWater >= 3.6 || customSoil >= 80) {
        return { level: 'CRITICAL', label: '🔴 CRITICAL HAZARD', color: '#ef4444', window: '35–45 min action window' };
      }
      if (customRain >= 24 || customWater >= 2.6 || customSoil >= 65) {
        return { level: 'WARNING', label: '🟠 WARNING THRESHOLD', color: '#f97316', window: '60–90 min early action window' };
      }
      if (customRain >= 14 || customWater >= 1.9 || customSoil >= 50) {
        return { level: 'ADVISORY', label: '🟡 EARLY ADVISORY', color: '#f59e0b', window: 'Routine monitoring advisory' };
      }
      return { level: 'NORMAL', label: '🟢 BASELINE NORMAL', color: '#10b981', window: 'Normal baseline operation' };
    }

    if (disasterType === 'LANDSLIDE') {
      if (customRain >= 60 || customSoil >= 90 || customTilt >= 4.0) {
        return { level: 'CRITICAL', label: '🚨 VERY CRITICAL (Imminent Slope Collapse)', color: '#ef4444', window: '< 25 min evacuation window' };
      }
      if (customRain >= 38 || customSoil >= 80 || customTilt >= 3.0) {
        return { level: 'CRITICAL', label: '🔴 CRITICAL SLOPE HAZARD', color: '#ef4444', window: '40–50 min action window' };
      }
      if (customRain >= 22 || customSoil >= 65 || customTilt >= 1.8) {
        return { level: 'WARNING', label: '🟠 WARNING THRESHOLD', color: '#f97316', window: '90–120 min warning window' };
      }
      return { level: 'NORMAL', label: '🟢 STABLE BASELINE', color: '#10b981', window: 'Slope nominal' };
    }

    // Earthquake
    if (customAccel >= 0.28) {
      return { level: 'CRITICAL', label: '🚨 VERY CRITICAL (Major Seismic Shaking)', color: '#ef4444', window: 'Peak structural hazard' };
    }
    if (customAccel >= 0.12) {
      return { level: 'WARNING', label: '🟠 WARNING (Moderate Tremor)', color: '#f97316', window: 'Subsurface activity detected' };
    }
    return { level: 'NORMAL', label: '🟢 BASELINE NORMAL', color: '#10b981', window: 'Nominal microseismic' };
  }, [disasterType, customRain, customWater, customSoil, customTilt, customAccel]);

  const handleApplyCustom = () => {
    if (!onApplyCustomScenario) return;
    onApplyCustomScenario({
      disasterType,
      locationId: currentLocation.id,
      rainfall: customRain,
      waterLevel: customWater,
      soilMoisture: customSoil,
      groundTilt: customTilt,
      groundAcceleration: customAccel,
      label: `Custom ${disasterType} Scenario`,
    });
  };

  const handleApplyPresetScenario = (type: 'CLOUDBURST' | 'FLASH_FLOOD' | 'LANDSLIDE_BREACH' | 'EARTHQUAKE_MAX' | 'BASELINE') => {
    if (!onApplyCustomScenario) return;

    if (type === 'CLOUDBURST') {
      setCustomRain(85.0);
      setCustomWater(4.8);
      setCustomSoil(92.0);
      onSelectDisasterType('FLOOD');
      onApplyCustomScenario({
        disasterType: 'FLOOD',
        locationId: currentLocation.id,
        rainfall: 85.0,
        waterLevel: 4.8,
        soilMoisture: 92.0,
        severityPreset: 'CRITICAL',
        label: 'Extreme Cloudburst Surge',
      });
    } else if (type === 'FLASH_FLOOD') {
      setCustomRain(58.0);
      setCustomWater(3.9);
      setCustomSoil(84.0);
      onSelectDisasterType('FLOOD');
      onApplyCustomScenario({
        disasterType: 'FLOOD',
        locationId: currentLocation.id,
        rainfall: 58.0,
        waterLevel: 3.9,
        soilMoisture: 84.0,
        severityPreset: 'CRITICAL',
        label: 'Rapid Inundation Flash Flood',
      });
    } else if (type === 'LANDSLIDE_BREACH') {
      setCustomRain(62.0);
      setCustomTilt(4.2);
      setCustomSoil(90.0);
      onSelectDisasterType('LANDSLIDE');
      onApplyCustomScenario({
        disasterType: 'LANDSLIDE',
        locationId: currentLocation.id,
        rainfall: 62.0,
        groundTilt: 4.2,
        soilMoisture: 90.0,
        severityPreset: 'CRITICAL',
        label: 'Slope Mantle Failure',
      });
    } else if (type === 'EARTHQUAKE_MAX') {
      setCustomAccel(0.35);
      onSelectDisasterType('EARTHQUAKE');
      onApplyCustomScenario({
        disasterType: 'EARTHQUAKE',
        locationId: currentLocation.id,
        groundAcceleration: 0.35,
        severityPreset: 'CRITICAL',
        label: '7.2 Richter Ground Acceleration',
      });
    } else {
      setCustomRain(6.0);
      setCustomWater(1.2);
      setCustomSoil(38.0);
      setCustomTilt(0.6);
      setCustomAccel(0.02);
      onApplyCustomScenario({
        disasterType,
        locationId: currentLocation.id,
        severityPreset: 'BASELINE',
        label: 'Normal Baseline Restore',
      });
    }
  };

  return (
    <div
      className="ps-card"
      style={{
        marginBottom: '20px',
        padding: '16px 20px',
        border: '1.5px solid var(--primary-emerald)',
        backgroundColor: 'var(--bg-card)',
        boxShadow: '0 4px 14px rgba(16, 185, 129, 0.08)',
        position: 'relative',
        transition: 'all 0.2s ease',
      }}
    >
      {/* Top Header Row */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '10px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
          <span
            style={{
              padding: '4px 10px',
              borderRadius: 'var(--radius-full)',
              backgroundColor: 'var(--primary-emerald-light)',
              color: 'var(--primary-emerald)',
              fontSize: '12px',
              fontWeight: 700,
              letterSpacing: '0.04em',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
            }}
          >
            <span>✨</span>
            <span>LIVE CLIENT DEMONSTRATION</span>
          </span>

          <span style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-primary)' }}>
            Target: <strong>📍 {currentLocation.name}, {currentLocation.state}</strong>
          </span>

          {/* Mode Switcher */}
          <div style={{ display: 'flex', backgroundColor: 'var(--bg-card-subtle)', borderRadius: 'var(--radius-full)', padding: '2px', border: '1px solid var(--border-subtle)' }}>
            <button
              type="button"
              style={{
                padding: '4px 12px',
                borderRadius: 'var(--radius-full)',
                fontSize: '12px',
                fontWeight: 600,
                backgroundColor: simulationMode === 'PRESET' ? 'var(--primary-emerald)' : 'transparent',
                color: simulationMode === 'PRESET' ? '#ffffff' : 'var(--text-secondary)',
                transition: 'all 0.15s ease',
              }}
              onClick={() => setSimulationMode('PRESET')}
            >
              Step Escalate
            </button>
            <button
              type="button"
              style={{
                padding: '4px 12px',
                borderRadius: 'var(--radius-full)',
                fontSize: '12px',
                fontWeight: 600,
                backgroundColor: simulationMode === 'CUSTOM' ? 'var(--primary-emerald)' : 'transparent',
                color: simulationMode === 'CUSTOM' ? '#ffffff' : 'var(--text-secondary)',
                transition: 'all 0.15s ease',
              }}
              onClick={() => setSimulationMode('CUSTOM')}
            >
              🎛️ Custom Sliders
            </button>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {/* Sensor Diagnostics Button */}
          <button
            type="button"
            className="ps-btn ps-btn-secondary"
            style={{
              fontSize: '12.5px',
              padding: '6px 12px',
              borderColor: currentStep >= 3 ? 'var(--risk-warning)' : 'var(--border-subtle)',
              backgroundColor: currentStep >= 3 ? 'var(--risk-warning-bg)' : 'transparent',
              color: currentStep >= 3 ? 'var(--risk-warning-text)' : 'var(--text-primary)',
              fontWeight: 700,
            }}
            onClick={onOpenDiagnostics}
          >
            🔍 Sensor Warnings &amp; Details ▼
          </button>

          <button
            type="button"
            style={{ fontSize: '12px', color: 'var(--text-muted)', padding: '4px 8px' }}
            onClick={() => setIsCollapsed(!isCollapsed)}
            aria-label="Toggle showcase player collapse"
          >
            {isCollapsed ? 'Expand Player ▼' : 'Minimize ▲'}
          </button>
        </div>
      </div>

      {/* Expanded Controls */}
      {!isCollapsed && (
        <div style={{ marginTop: '14px', paddingTop: '14px', borderTop: '1px solid var(--border-subtle)', display: 'flex', flexDirection: 'column', gap: '14px' }}>
          {/* Scenario Selector Row */}
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Scenario:</span>
              {[
                { type: 'FLOOD' as DisasterType, label: '🌊 Flood Surge' },
                { type: 'LANDSLIDE' as DisasterType, label: '⛰️ Slope Landslide' },
                { type: 'EARTHQUAKE' as DisasterType, label: '⚡ Earth Wake' },
              ].map((sc) => (
                <button
                  key={sc.type}
                  type="button"
                  className={`ps-quick-pill ${disasterType === sc.type ? 'active' : ''}`}
                  style={disasterType === sc.type ? { backgroundColor: 'var(--primary-emerald)', color: '#fff', borderColor: 'var(--primary-emerald)' } : {}}
                  onClick={() => onSelectDisasterType(sc.type)}
                >
                  {sc.label}
                </button>
              ))}
            </div>

            {/* Quick Extreme Disaster Presets */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Extreme Presets:</span>
              <button
                type="button"
                className="ps-quick-pill"
                style={{ fontSize: '11px', color: '#b91c1c', backgroundColor: '#fef2f2', borderColor: '#fecaca' }}
                onClick={() => handleApplyPresetScenario('CLOUDBURST')}
                title="Extreme Cloudburst (85 mm/h, 4.8m water, 92% soil)"
              >
                ⛈️ Cloudburst Surge
              </button>
              <button
                type="button"
                className="ps-quick-pill"
                style={{ fontSize: '11px', color: '#c2410c', backgroundColor: '#fff7ed', borderColor: '#fed7aa' }}
                onClick={() => handleApplyPresetScenario('FLASH_FLOOD')}
                title="Flash Flood (58 mm/h, 3.9m water, 84% soil)"
              >
                🌊 Flash Flood
              </button>
              <button
                type="button"
                className="ps-quick-pill"
                style={{ fontSize: '11px', color: '#15803d', backgroundColor: '#f0fdf4', borderColor: '#bbf7d0' }}
                onClick={() => handleApplyPresetScenario('BASELINE')}
                title="Restore nominal baseline"
              >
                ⟲ Restore Normal
              </button>
            </div>
          </div>

          {/* 1. PRESET MODE (Step 1-4 Escalator) */}
          {simulationMode === 'PRESET' ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
                <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
                  Step progression demonstrating nominal conditions escalating to critical emergency:
                </div>

                {/* Playback Actions */}
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <button
                    type="button"
                    className={`ps-btn ${isPlaying ? 'ps-btn-secondary' : 'ps-btn-primary'}`}
                    style={{ fontSize: '13px', padding: '6px 14px' }}
                    onClick={isPlaying ? onPause : onPlay}
                    disabled={loading}
                  >
                    {isPlaying ? '⏸ Pause' : '▶ Play Simulation'}
                  </button>

                  <button
                    type="button"
                    className="ps-btn ps-btn-secondary"
                    style={{ fontSize: '13px', padding: '6px 12px' }}
                    onClick={onStepForward}
                    disabled={isPlaying || currentStep >= maxSteps || loading}
                    title="Advance to next hazard progression step"
                  >
                    Step +1 ⏭
                  </button>

                  <button
                    type="button"
                    className="ps-btn ps-btn-secondary"
                    style={{ fontSize: '13px', padding: '6px 12px' }}
                    onClick={onReset}
                    disabled={isPlaying || loading}
                    title="Reset all sensors back to normal baseline"
                  >
                    ⟲ Reset
                  </button>
                </div>
              </div>

              {/* Stepper Progress Bar */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '8px' }}>
                {stepLabels.map((sl) => {
                  const isActive = currentStep === sl.step;
                  const isPast = currentStep > sl.step;

                  return (
                    <button
                      key={sl.step}
                      type="button"
                      style={{
                        padding: '8px 10px',
                        borderRadius: 'var(--radius-sm)',
                        border: `1.5px solid ${isActive ? 'var(--primary-emerald)' : 'var(--border-subtle)'}`,
                        backgroundColor: isActive ? 'var(--primary-emerald-light)' : isPast ? 'var(--bg-hover)' : 'var(--bg-card-subtle)',
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'center',
                        cursor: 'pointer',
                        transition: 'all 0.15s ease',
                      }}
                      onClick={() => onJumpStep(sl.step)}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '12px', fontWeight: 700, color: 'var(--text-primary)' }}>
                        <span>{sl.icon}</span>
                        <span>Step {sl.step}</span>
                      </div>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '2px' }}>
                        {sl.label}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          ) : (
            /* 2. CUSTOM SLIDER SIMULATION MODE */
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px', backgroundColor: 'var(--bg-card-subtle)', padding: '16px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
                <div>
                  <h4 style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-primary)' }}>
                    🎛️ Custom Sensor Injector (Live Parametric Control)
                  </h4>
                  <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                    Drag custom sensor sliders to simulate any extreme physical condition in 📍 {currentLocation.name}.
                  </p>
                </div>

                {/* Predicted Severity Pill */}
                <div style={{ padding: '6px 14px', borderRadius: 'var(--radius-full)', backgroundColor: 'var(--bg-card)', border: `1.5px solid ${predictedCustomSeverity.color}`, display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ fontSize: '12px', fontWeight: 800, color: predictedCustomSeverity.color }}>
                    {predictedCustomSeverity.label}
                  </span>
                  <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                    • {predictedCustomSeverity.window}
                  </span>
                </div>
              </div>

              {/* Sliders Grid */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '14px' }}>
                {disasterType === 'FLOOD' && (
                  <>
                    <div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '4px' }}>
                        <span>🌧 Rainfall Intensity</span>
                        <strong>{customRain} mm/h</strong>
                      </div>
                      <input
                        type="range"
                        min="0"
                        max="110"
                        step="1"
                        value={customRain}
                        onChange={(e) => setCustomRain(parseFloat(e.target.value))}
                        style={{ width: '100%', accentColor: 'var(--primary-emerald)', cursor: 'pointer' }}
                      />
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '10px', color: 'var(--text-muted)' }}>
                        <span>0 mm (Dry)</span>
                        <span>25 mm (Warning)</span>
                        <span>110 mm (Cloudburst)</span>
                      </div>
                    </div>

                    <div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '4px' }}>
                        <span>💧 River Water Level</span>
                        <strong>{customWater} m</strong>
                      </div>
                      <input
                        type="range"
                        min="0.5"
                        max="6.0"
                        step="0.1"
                        value={customWater}
                        onChange={(e) => setCustomWater(parseFloat(e.target.value))}
                        style={{ width: '100%', accentColor: 'var(--primary-emerald)', cursor: 'pointer' }}
                      />
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '10px', color: 'var(--text-muted)' }}>
                        <span>0.5 m (Low)</span>
                        <span>2.8 m (Warning)</span>
                        <span>6.0 m (Severe Flood)</span>
                      </div>
                    </div>

                    <div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '4px' }}>
                        <span>🌱 Soil Saturation</span>
                        <strong>{customSoil}%</strong>
                      </div>
                      <input
                        type="range"
                        min="10"
                        max="100"
                        step="1"
                        value={customSoil}
                        onChange={(e) => setCustomSoil(parseFloat(e.target.value))}
                        style={{ width: '100%', accentColor: 'var(--primary-emerald)', cursor: 'pointer' }}
                      />
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '10px', color: 'var(--text-muted)' }}>
                        <span>10% (Dry)</span>
                        <span>65% (Warning)</span>
                        <span>100% (Saturated)</span>
                      </div>
                    </div>
                  </>
                )}

                {disasterType === 'LANDSLIDE' && (
                  <>
                    <div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '4px' }}>
                        <span>🌧 Rainfall Intensity</span>
                        <strong>{customRain} mm/h</strong>
                      </div>
                      <input
                        type="range"
                        min="0"
                        max="100"
                        step="1"
                        value={customRain}
                        onChange={(e) => setCustomRain(parseFloat(e.target.value))}
                        style={{ width: '100%', accentColor: 'var(--primary-emerald)' }}
                      />
                    </div>
                    <div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '4px' }}>
                        <span>📐 Geotechnical Tilt</span>
                        <strong>{customTilt}°</strong>
                      </div>
                      <input
                        type="range"
                        min="0"
                        max="6.0"
                        step="0.1"
                        value={customTilt}
                        onChange={(e) => setCustomTilt(parseFloat(e.target.value))}
                        style={{ width: '100%', accentColor: 'var(--primary-emerald)' }}
                      />
                    </div>
                    <div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '4px' }}>
                        <span>🌱 Slope Saturation</span>
                        <strong>{customSoil}%</strong>
                      </div>
                      <input
                        type="range"
                        min="20"
                        max="100"
                        step="1"
                        value={customSoil}
                        onChange={(e) => setCustomSoil(parseFloat(e.target.value))}
                        style={{ width: '100%', accentColor: 'var(--primary-emerald)' }}
                      />
                    </div>
                  </>
                )}

                {disasterType === 'EARTHQUAKE' && (
                  <>
                    <div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '4px' }}>
                        <span>⚡ Ground Acceleration</span>
                        <strong>{customAccel} g</strong>
                      </div>
                      <input
                        type="range"
                        min="0.01"
                        max="0.50"
                        step="0.01"
                        value={customAccel}
                        onChange={(e) => setCustomAccel(parseFloat(e.target.value))}
                        style={{ width: '100%', accentColor: 'var(--primary-emerald)' }}
                      />
                    </div>
                  </>
                )}
              </div>

              {/* Action Buttons */}
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: '10px', marginTop: '6px' }}>
                <button
                  type="button"
                  className="ps-btn ps-btn-secondary"
                  style={{ fontSize: '12.5px', padding: '6px 14px' }}
                  onClick={() => handleApplyPresetScenario('BASELINE')}
                >
                  Reset Baseline
                </button>

                <button
                  type="button"
                  className="ps-btn ps-btn-primary"
                  style={{ fontSize: '13px', padding: '7px 18px', fontWeight: 700 }}
                  onClick={handleApplyCustom}
                >
                  🚀 Apply Custom Scenario to {currentLocation.name} →
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
