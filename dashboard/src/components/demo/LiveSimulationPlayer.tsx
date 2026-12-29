import React, { useState, useMemo } from 'react';
import type { DisasterType } from '../../api/types';
import type { MonitoredLocation } from '../../types/dashboard';
import type { CustomScenarioParams } from '../../hooks/useDisasterData';

interface LiveSimulationPlayerProps {
  disasterType: DisasterType;
  onSelectDisasterType: (type: DisasterType) => void;
  targetLocationId: string;
  onSelectTargetLocation: (id: string) => void;
  availableLocations: MonitoredLocation[];
  currentStep: number;
  maxSteps: number;
  isPlaying: boolean;
  speed: number;
  onSetSpeed: (s: number) => void;
  onPlay: () => void;
  onPause: () => void;
  onStepForward: () => void;
  onStepBackward?: () => void;
  onReset: () => void;
  onResetAll?: () => void;
  onJumpStep: (step: number) => void;
  onApplyCustomScenario?: (params: CustomScenarioParams) => void;
  loading: boolean;
}

type StudioMode = 'PRESET' | 'CUSTOM';

export const LiveSimulationPlayer: React.FC<LiveSimulationPlayerProps> = ({
  disasterType,
  onSelectDisasterType,
  targetLocationId,
  onSelectTargetLocation,
  availableLocations,
  currentStep,
  maxSteps = 4,
  isPlaying,
  speed,
  onSetSpeed,
  onPlay,
  onPause,
  onStepForward,
  onStepBackward,
  onReset,
  onResetAll,
  onJumpStep,
  onApplyCustomScenario,
  loading,
}) => {
  const [studioMode, setStudioMode] = useState<StudioMode>('PRESET');

  // Custom Scenario Slider States
  const [customRain, setCustomRain] = useState<number>(38.0);
  const [customWater, setCustomWater] = useState<number>(3.2);
  const [customSoil, setCustomSoil] = useState<number>(72.0);
  const [customTilt, setCustomTilt] = useState<number>(2.5);
  const [customAccel, setCustomAccel] = useState<number>(0.14);

  // Calculate live preview of predicted hazard severity & action window for custom sliders
  const predictedSeverity = useMemo(() => {
    if (disasterType === 'FLOOD') {
      if (customRain >= 42 || customWater >= 3.6 || customSoil >= 80) {
        return { level: 'CRITICAL', label: 'CRITICAL (S4/S5)', color: '#ef4444', window: '35–45 min action window' };
      }
      if (customRain >= 24 || customWater >= 2.6 || customSoil >= 65) {
        return { level: 'WARNING', label: 'WARNING (S2/S3)', color: '#f59e0b', window: '90–120 min early action window' };
      }
      if (customRain >= 14 || customWater >= 1.9 || customSoil >= 50) {
        return { level: 'ADVISORY', label: 'ADVISORY (S1)', color: '#38bdf8', window: 'Routine monitoring advisory' };
      }
      return { level: 'NORMAL', label: 'BASELINE NORMAL (S0)', color: '#10b981', window: 'Normal baseline operation' };
    }

    if (disasterType === 'LANDSLIDE') {
      if (customRain >= 38 || customSoil >= 80 || customTilt >= 3.2) {
        return { level: 'CRITICAL', label: 'CRITICAL (S4/S5)', color: '#ef4444', window: '40–50 min action window' };
      }
      if (customRain >= 22 || customSoil >= 65 || customTilt >= 1.8) {
        return { level: 'WARNING', label: 'WARNING (S2/S3)', color: '#f59e0b', window: '90–120 min warning window' };
      }
      if (customRain >= 12 || customSoil >= 50 || customTilt >= 1.0) {
        return { level: 'ADVISORY', label: 'ADVISORY (S1)', color: '#38bdf8', window: 'Early slope stress advisory' };
      }
      return { level: 'NORMAL', label: 'BASELINE NORMAL (S0)', color: '#10b981', window: 'Slope stable' };
    }

    // Earthquake
    if (customAccel >= 0.22) {
      return { level: 'CRITICAL', label: 'CRITICAL (S4/S5)', color: '#ef4444', window: 'Peak seismic hazard' };
    }
    if (customAccel >= 0.10) {
      return { level: 'WARNING', label: 'WARNING (S2/S3)', color: '#f59e0b', window: 'Moderate ground vibration' };
    }
    if (customAccel >= 0.04) {
      return { level: 'ADVISORY', label: 'ADVISORY (S1)', color: '#38bdf8', window: 'Minor tremor detected' };
    }
    return { level: 'NORMAL', label: 'BASELINE NORMAL (S0)', color: '#10b981', window: 'Micro-seismic background' };
  }, [disasterType, customRain, customWater, customSoil, customTilt, customAccel]);

  const stepLabels: Record<DisasterType, string[]> = {
    FLOOD: [
      'Step 1: Baseline Normal (Rain: 6mm, Water: 1.2m) — S0 Safe',
      'Step 2: Early Advisory (Rain: 18mm, Water: 2.1m) — S1 Monitoring',
      'Step 3: Warning Threshold (Rain: 36mm, Water: 3.1m) — S3 Action Window (90 min)',
      'Step 4: Critical Inundation (Rain: 58mm, Water: 4.2m) — S4 Urgent Window (45 min)',
    ],
    LANDSLIDE: [
      'Step 1: Baseline Normal (Rain: 5mm, Soil: 42%, Tilt: 0.6°) — S0 Safe',
      'Step 2: Early Advisory (Rain: 18mm, Soil: 56%, Tilt: 1.2°) — S1 Saturation',
      'Step 3: Warning Threshold (Rain: 32mm, Soil: 74%, Tilt: 2.4°) — S3 Slope Warning',
      'Step 4: Critical Instability (Rain: 48mm, Soil: 88%, Tilt: 4.1°) — S4 Breach Window',
    ],
    EARTHQUAKE: [
      'Step 1: Baseline Ambient Seismic (0.02g, 0.12mm/s) — S0 Normal',
      'Step 2: Early Advisory Tremor (0.06g, 0.35mm/s) — S1 Advisory',
      'Step 3: Warning Vibration (0.14g, 0.82mm/s) — S3 Warning',
      'Step 4: Critical Ground Motion Peak (0.32g, 1.65mm/s) — S4 Critical',
    ],
  };

  const steps = stepLabels[disasterType] || stepLabels.FLOOD;
  const currentStepLabel = steps[currentStep - 1] || steps[0];

  const handleApplyCustom = () => {
    if (!onApplyCustomScenario) return;
    onApplyCustomScenario({
      disasterType,
      locationId: targetLocationId,
      rainfall: customRain,
      waterLevel: customWater,
      soilMoisture: customSoil,
      groundTilt: customTilt,
      groundAcceleration: customAccel,
    });
  };

  const handleTriggerPreset = (preset: 'BASELINE' | 'ADVISORY' | 'WARNING' | 'CRITICAL') => {
    if (preset === 'BASELINE') onJumpStep(1);
    else if (preset === 'ADVISORY') onJumpStep(2);
    else if (preset === 'WARNING') onJumpStep(3);
    else onJumpStep(4);
  };

  return (
    <div className="live-sim-player-card">
      {/* Top Banner Row */}
      <div className="sim-player-top">
        <div className="sim-title-group">
          <span className="sim-pulse-dot"></span>
          <h3 className="sim-title">STEP-BY-STEP HAZARD SIMULATION ENGINE</h3>
          <span className="sim-api-badge">
            ⚡ Backend Pipeline: <code>POST /api/v1/disasters/{disasterType.toLowerCase()}/simulate</code>
          </span>
        </div>

        {/* Mode Switcher Tabs */}
        <div className="sim-mode-switcher">
          <button
            type="button"
            className={`sim-mode-tab ${studioMode === 'PRESET' ? 'active' : ''}`}
            onClick={() => setStudioMode('PRESET')}
          >
            ⚡ Step Severity Presets
          </button>
          <button
            type="button"
            className={`sim-mode-tab ${studioMode === 'CUSTOM' ? 'active' : ''}`}
            onClick={() => setStudioMode('CUSTOM')}
          >
            🎛️ Custom Scenario Studio
          </button>
        </div>

        <div className="sim-quick-info">
          {loading ? (
            <span className="sim-loading-pill">
              <span className="spinning">⏳</span> Calculating 13-stage pipeline &amp; writing data log...
            </span>
          ) : (
            <span className="sim-ready-pill">● Simulation Engine Ready</span>
          )}
        </div>
      </div>

      {/* Control Configuration Bar */}
      <div className="sim-controls-row">
        {/* Disaster Type Selector */}
        <div className="sim-field-group">
          <label className="sim-field-label">Hazard Type:</label>
          <div className="sim-type-buttons">
            <button
              type="button"
              className={`sim-type-btn ${disasterType === 'FLOOD' ? 'active-flood' : ''}`}
              onClick={() => onSelectDisasterType('FLOOD')}
            >
              🌧️ Flood &amp; Rainfall
            </button>
            <button
              type="button"
              className={`sim-type-btn ${disasterType === 'LANDSLIDE' ? 'active-landslide' : ''}`}
              onClick={() => onSelectDisasterType('LANDSLIDE')}
            >
              ⛰️ Landslide Saturation
            </button>
            <button
              type="button"
              className={`sim-type-btn ${disasterType === 'EARTHQUAKE' ? 'active-quake' : ''}`}
              onClick={() => onSelectDisasterType('EARTHQUAKE')}
            >
              🌎 Earthquake Seismic
            </button>
          </div>
        </div>

        {/* Target Location Selector (All 12 Stations) */}
        <div className="sim-field-group">
          <label className="sim-field-label">Target Station:</label>
          <select
            className="sim-location-select"
            value={targetLocationId}
            onChange={(e) => onSelectTargetLocation(e.target.value)}
          >
            {availableLocations.map((loc) => {
              const statusTag =
                loc.severity === 'CRITICAL'
                  ? '🔴 Critical'
                  : loc.severity === 'WARNING'
                  ? '🟡 Warning'
                  : loc.severity === 'MONITORING'
                  ? '🔵 Advisory'
                  : '🟢 Normal';
              return (
                <option key={loc.id} value={loc.id}>
                  {loc.name} — [{statusTag}]
                </option>
              );
            })}
          </select>
        </div>

        {/* Reset All Stations Button */}
        {onResetAll && (
          <button
            type="button"
            className="btn-reset-all"
            onClick={onResetAll}
            title="Reset all 12 stations to Baseline Normal (Active Events: 0)"
          >
            ↺ Reset All to Baseline
          </button>
        )}
      </div>

      {/* MODE 1: STEP PRESET PLAYER */}
      {studioMode === 'PRESET' && (
        <div className="sim-preset-view">
          {/* Quick Severity Level Action Buttons */}
          <div className="sim-presets-bar">
            <span className="preset-bar-title">Trigger Severity Scenario:</span>
            <div className="preset-buttons-group">
              <button
                type="button"
                className={`preset-btn btn-preset-baseline ${currentStep === 1 ? 'is-active' : ''}`}
                onClick={() => handleTriggerPreset('BASELINE')}
                title="Normal seasonal baseline (Rain: 6mm, Water: 1.2m)"
              >
                <span>🟢</span> Baseline (Normal S0)
              </button>
              <button
                type="button"
                className={`preset-btn btn-preset-advisory ${currentStep === 2 ? 'is-active' : ''}`}
                onClick={() => handleTriggerPreset('ADVISORY')}
                title="Early advisory trend (Rain: 18mm, Water: 2.1m)"
              >
                <span>🔵</span> Early Advisory (S1)
              </button>
              <button
                type="button"
                className={`preset-btn btn-preset-warning ${currentStep === 3 ? 'is-active' : ''}`}
                onClick={() => handleTriggerPreset('WARNING')}
                title="Warning threshold breach (Rain: 36mm, Water: 3.1m)"
              >
                <span>🟡</span> Warning Threshold (S3)
              </button>
              <button
                type="button"
                className={`preset-btn btn-preset-critical ${currentStep === 4 ? 'is-active' : ''}`}
                onClick={() => handleTriggerPreset('CRITICAL')}
                title="Critical pre-disaster action window (Rain: 58mm, Water: 4.2m)"
              >
                <span>🔴</span> Critical Action Window (S4)
              </button>
            </div>
          </div>

          {/* Playback Controls & Timeline */}
          <div className="sim-playback-row">
            <div className="sim-playback-group">
              {isPlaying ? (
                <button
                  type="button"
                  className="sim-play-btn btn-pause"
                  onClick={onPause}
                  title="Pause Simulation"
                >
                  <span>⏸</span> Pause
                </button>
              ) : (
                <button
                  type="button"
                  className="sim-play-btn btn-play"
                  onClick={onPlay}
                  disabled={loading}
                  title="Play live step progression"
                >
                  <span>▶</span> Play Auto-Progression
                </button>
              )}

              {onStepBackward && (
                <button
                  type="button"
                  className="sim-ctrl-btn"
                  onClick={onStepBackward}
                  disabled={loading || currentStep <= 1}
                  title="Step Backward"
                >
                  <span>⏮ Previous</span>
                </button>
              )}

              <button
                type="button"
                className="sim-ctrl-btn"
                onClick={onStepForward}
                disabled={loading}
                title="Advance 1 simulation step"
              >
                <span>⏭ Step Next</span>
              </button>

              <button
                type="button"
                className="sim-ctrl-btn"
                onClick={onReset}
                disabled={loading}
                title="Reset target station to Step 1"
              >
                <span>↺ Reset Station</span>
              </button>

              <div className="sim-speed-toggle">
                <button
                  type="button"
                  className={`speed-btn ${speed === 1 ? 'active' : ''}`}
                  onClick={() => onSetSpeed(1)}
                >
                  1x
                </button>
                <button
                  type="button"
                  className={`speed-btn ${speed === 2 ? 'active' : ''}`}
                  onClick={() => onSetSpeed(2)}
                >
                  2x
                </button>
              </div>
            </div>
          </div>

          {/* Interactive Step Timeline Progress Bar */}
          <div className="sim-timeline-container">
            <div className="sim-timeline-meta">
              <div className="timeline-step-indicator">
                <span className="step-number-tag">
                  STEP {currentStep} of {maxSteps}
                </span>
                <span className="step-description-text">{currentStepLabel}</span>
              </div>
              <span className="timeline-clock">
                Simulation Offset: <strong>+{(currentStep - 1) * 15} min</strong>
              </span>
            </div>

            {/* Progress Bar Track */}
            <div className="sim-progress-track">
              <div
                className={`sim-progress-fill fill-${disasterType.toLowerCase()}`}
                style={{ width: `${(currentStep / maxSteps) * 100}%` }}
              />
            </div>

            {/* Step Checkpoints */}
            <div className="sim-checkpoints-row">
              {[1, 2, 3, 4].map((stepNum) => {
                const isCompleted = stepNum <= currentStep;
                const isCurrent = stepNum === currentStep;
                return (
                  <button
                    key={stepNum}
                    type="button"
                    className={`checkpoint-btn ${isCompleted ? 'completed' : ''} ${
                      isCurrent ? 'current' : ''
                    }`}
                    onClick={() => onJumpStep(stepNum)}
                    title={`Jump to Step ${stepNum}`}
                  >
                    <span className="checkpoint-dot"></span>
                    <span className="checkpoint-label">
                      {stepNum === 1
                        ? '1. Baseline'
                        : stepNum === 2
                        ? '2. Advisory'
                        : stepNum === 3
                        ? '3. Warning'
                        : '4. Critical'}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* MODE 2: CUSTOM SCENARIO BUILDER (SLIDERS & PARAMETERS) */}
      {studioMode === 'CUSTOM' && (
        <div className="sim-custom-view">
          <div className="custom-builder-header">
            <div className="custom-builder-info">
              <span className="builder-title">Interactive Sensor Telemetry Sliders:</span>
              <p className="builder-subtitle">
                Adjust parameters to simulate custom flash flooding, slope stress, or seismic ground motion.
              </p>
            </div>

            {/* Live Predicted Severity Badge */}
            <div className="sim-predicted-pill" style={{ borderColor: predictedSeverity.color }}>
              <span className="predicted-label">Live Evaluation:</span>
              <span className="predicted-value" style={{ color: predictedSeverity.color }}>
                {predictedSeverity.label}
              </span>
              <span className="predicted-window">({predictedSeverity.window})</span>
            </div>
          </div>

          {/* Sliders Grid */}
          <div className="custom-sliders-grid">
            {disasterType === 'FLOOD' && (
              <>
                <div className="slider-card">
                  <div className="slider-label-row">
                    <span className="slider-name">🌧️ Rainfall Rate:</span>
                    <span className="slider-val-badge">{customRain.toFixed(1)} mm</span>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="80"
                    step="0.5"
                    value={customRain}
                    onChange={(e) => setCustomRain(parseFloat(e.target.value))}
                    className="sim-slider"
                  />
                  <div className="slider-ticks">
                    <span>0 mm (Normal)</span>
                    <span>25 mm (Warning)</span>
                    <span>42 mm (Critical)</span>
                    <span>80 mm</span>
                  </div>
                </div>

                <div className="slider-card">
                  <div className="slider-label-row">
                    <span className="slider-name">🌊 River Water Level:</span>
                    <span className="slider-val-badge">{customWater.toFixed(2)} m</span>
                  </div>
                  <input
                    type="range"
                    min="0.5"
                    max="5.5"
                    step="0.1"
                    value={customWater}
                    onChange={(e) => setCustomWater(parseFloat(e.target.value))}
                    className="sim-slider"
                  />
                  <div className="slider-ticks">
                    <span>1.2 m (Normal)</span>
                    <span>2.6 m (Warning)</span>
                    <span>3.6 m (Critical)</span>
                    <span>5.5 m</span>
                  </div>
                </div>

                <div className="slider-card">
                  <div className="slider-label-row">
                    <span className="slider-name">🌱 Catchment Soil Moisture:</span>
                    <span className="slider-val-badge">{customSoil.toFixed(0)} %</span>
                  </div>
                  <input
                    type="range"
                    min="10"
                    max="100"
                    step="1"
                    value={customSoil}
                    onChange={(e) => setCustomSoil(parseFloat(e.target.value))}
                    className="sim-slider"
                  />
                  <div className="slider-ticks">
                    <span>35% (Dry)</span>
                    <span>65% (Saturated)</span>
                    <span>80% (Near Capacity)</span>
                    <span>100%</span>
                  </div>
                </div>
              </>
            )}

            {disasterType === 'LANDSLIDE' && (
              <>
                <div className="slider-card">
                  <div className="slider-label-row">
                    <span className="slider-name">🌧️ Hillside Rainfall:</span>
                    <span className="slider-val-badge">{customRain.toFixed(1)} mm</span>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="80"
                    step="0.5"
                    value={customRain}
                    onChange={(e) => setCustomRain(parseFloat(e.target.value))}
                    className="sim-slider"
                  />
                  <div className="slider-ticks">
                    <span>0 mm</span>
                    <span>22 mm (Warning)</span>
                    <span>38 mm (Critical)</span>
                    <span>80 mm</span>
                  </div>
                </div>

                <div className="slider-card">
                  <div className="slider-label-row">
                    <span className="slider-name">⛰️ Soil Saturation Ratio:</span>
                    <span className="slider-val-badge">{customSoil.toFixed(0)} %</span>
                  </div>
                  <input
                    type="range"
                    min="10"
                    max="100"
                    step="1"
                    value={customSoil}
                    onChange={(e) => setCustomSoil(parseFloat(e.target.value))}
                    className="sim-slider"
                  />
                  <div className="slider-ticks">
                    <span>40% (Normal)</span>
                    <span>68% (Warning)</span>
                    <span>82% (Critical)</span>
                    <span>100%</span>
                  </div>
                </div>

                <div className="slider-card">
                  <div className="slider-label-row">
                    <span className="slider-name">📐 Ground Inclinometer Tilt:</span>
                    <span className="slider-val-badge">{customTilt.toFixed(1)}°</span>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="6.0"
                    step="0.1"
                    value={customTilt}
                    onChange={(e) => setCustomTilt(parseFloat(e.target.value))}
                    className="sim-slider"
                  />
                  <div className="slider-ticks">
                    <span>0.6° (Stable)</span>
                    <span>1.8° (Warning)</span>
                    <span>3.2° (Critical)</span>
                    <span>6.0°</span>
                  </div>
                </div>
              </>
            )}

            {disasterType === 'EARTHQUAKE' && (
              <>
                <div className="slider-card">
                  <div className="slider-label-row">
                    <span className="slider-name">🌎 Peak Ground Acceleration (PGA):</span>
                    <span className="slider-val-badge">{customAccel.toFixed(2)} g</span>
                  </div>
                  <input
                    type="range"
                    min="0.01"
                    max="0.50"
                    step="0.01"
                    value={customAccel}
                    onChange={(e) => setCustomAccel(parseFloat(e.target.value))}
                    className="sim-slider"
                  />
                  <div className="slider-ticks">
                    <span>0.02g (Baseline)</span>
                    <span>0.10g (Warning)</span>
                    <span>0.22g (Critical)</span>
                    <span>0.50g</span>
                  </div>
                </div>

                <div className="slider-card">
                  <div className="slider-label-row">
                    <span className="slider-name">📊 Seismic Vibration Velocity:</span>
                    <span className="slider-val-badge">{(customAccel * 5.2).toFixed(2)} mm/s</span>
                  </div>
                  <div className="computed-sensor-display">
                    Calculated from Ground Acceleration coupling. Peak velocity scales dynamically.
                  </div>
                </div>
              </>
            )}
          </div>

          {/* Apply Custom Scenario Button */}
          <div className="custom-apply-row">
            <button
              type="button"
              className="btn-apply-custom"
              onClick={handleApplyCustom}
              disabled={loading}
            >
              <span>⚡</span> Apply Custom Scenario to Selected Station &amp; Generate Data Log
            </button>

            <button
              type="button"
              className="btn-reset-custom"
              onClick={() => {
                setCustomRain(disasterType === 'FLOOD' ? 6.2 : 5.0);
                setCustomWater(1.2);
                setCustomSoil(disasterType === 'FLOOD' ? 38 : 42);
                setCustomTilt(0.6);
                setCustomAccel(0.02);
              }}
            >
              ↺ Reset Sliders
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
