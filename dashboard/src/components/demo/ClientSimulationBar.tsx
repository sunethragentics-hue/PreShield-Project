import React, { useState } from 'react';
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

const TIMELINE_STAGES = [
  { step: 1, label: 'Safe', time: '12:00 PM', emoji: '🟢', cls: 'safe', fill: 14 },
  { step: 2, label: 'Watch', time: '12:45 PM', emoji: '🟡', cls: 'watch', fill: 42 },
  { step: 3, label: 'Warning', time: '1:30 PM', emoji: '🟠', cls: 'warning', fill: 72 },
  { step: 4, label: 'Danger', time: '2:15 PM', emoji: '🔴', cls: 'critical', fill: 100 },
] as const;

export const ClientSimulationBar: React.FC<ClientSimulationBarProps> = ({
  currentLocation,
  disasterType,
  onSelectDisasterType,
  currentStep,
  isPlaying,
  onPlay,
  onPause,
  onReset,
  onJumpStep,
  onApplyCustomScenario,
  loading,
}) => {
  const [showSliders, setShowSliders] = useState(false);

  const [rain, setRain] = useState(6);
  const [water, setWater] = useState(1.2);
  const [soil, setSoil] = useState(38);
  const [tilt, setTilt] = useState(0.6);
  const [shake, setShake] = useState(0.02);

  const hazards: { type: DisasterType; label: string; icon: string }[] = [
    { type: 'FLOOD', label: 'Flood', icon: '🌊' },
    { type: 'LANDSLIDE', label: 'Landslide', icon: '⛰️' },
    { type: 'EARTHQUAKE', label: 'Quake', icon: '⚡' },
  ];

  const activeStage = TIMELINE_STAGES.find((s) => s.step === currentStep) || TIMELINE_STAGES[0];

  const handleHazardChange = (type: DisasterType) => {
    onSelectDisasterType(type);
    if (onApplyCustomScenario) {
      onApplyCustomScenario({
        disasterType: type,
        locationId: currentLocation.id,
        severityPreset: currentStep >= 4 ? 'CRITICAL' : currentStep === 3 ? 'WARNING' : currentStep === 2 ? 'ADVISORY' : 'BASELINE',
      });
    }
  };

  const applyCustom = () => {
    if (!onApplyCustomScenario) return;
    if (disasterType === 'FLOOD') {
      onApplyCustomScenario({
        disasterType,
        locationId: currentLocation.id,
        rainfall: rain,
        waterLevel: water,
        soilMoisture: soil,
      });
    } else if (disasterType === 'LANDSLIDE') {
      onApplyCustomScenario({
        disasterType,
        locationId: currentLocation.id,
        rainfall: rain,
        soilMoisture: soil,
        groundTilt: tilt,
      });
    } else {
      onApplyCustomScenario({
        disasterType,
        locationId: currentLocation.id,
        groundAcceleration: shake,
      });
    }
  };

  const syncSlidersToStage = (step: number) => {
    if (step === 1) {
      setRain(6); setWater(1.2); setSoil(38); setTilt(0.6); setShake(0.02);
    } else if (step === 2) {
      setRain(19); setWater(2.1); setSoil(55); setTilt(1.3); setShake(0.06);
    } else if (step === 3) {
      setRain(38); setWater(3.1); setSoil(73); setTilt(2.5); setShake(0.14);
    } else {
      setRain(64); setWater(4.3); setSoil(88); setTilt(4.2); setShake(0.32);
    }
  };

  return (
    <section className="sui-demo-bar" aria-label="Live simulation demo">
      <div className="sui-demo-row">
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
          <span style={{ fontSize: 12.5, fontWeight: 800, color: 'var(--sui-text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>
            Live Demo
          </span>

          <div className="sui-seg-group">
            {hazards.map((h) => (
              <button
                key={h.type}
                type="button"
                className={`sui-seg-btn ${disasterType === h.type ? 'active' : ''}`}
                onClick={() => handleHazardChange(h.type)}
              >
                <span>{h.icon}</span>
                <span>{h.label}</span>
              </button>
            ))}
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          <button
            type="button"
            className="sui-btn sui-btn-primary"
            style={{ padding: '8px 16px', fontSize: 13 }}
            onClick={isPlaying ? onPause : onPlay}
            disabled={loading}
          >
            {isPlaying ? (
              <>
                <span className="sui-live-pulse" />
                <span>Pause</span>
              </>
            ) : (
              <span>{currentStep >= 4 ? '↻ Replay story' : '▶ Play story'}</span>
            )}
          </button>

          <button
            type="button"
            className="sui-btn sui-btn-soft"
            style={{ padding: '8px 14px', fontSize: 13 }}
            onClick={() => {
              syncSlidersToStage(1);
              onReset();
            }}
            disabled={loading}
          >
            Reset
          </button>

          <button
            type="button"
            className="sui-btn sui-btn-soft"
            style={{ padding: '8px 14px', fontSize: 13 }}
            onClick={() => setShowSliders((s) => !s)}
          >
            {showSliders ? 'Hide' : 'Sliders'}
          </button>
        </div>
      </div>

      {/* Animated Timeline Story Track */}
      <div className="sui-timeline">
        <div className="sui-timeline-track">
          <div
            className={`sui-timeline-fill ${activeStage.cls}`}
            style={{ width: `${activeStage.fill}%` }}
          />
        </div>

        <div className="sui-timeline-steps">
          {TIMELINE_STAGES.map((st) => {
            const active = currentStep === st.step;
            return (
              <button
                key={st.step}
                type="button"
                className={`sui-step-btn ${active ? `active ${st.cls}` : ''}`}
                onClick={() => {
                  syncSlidersToStage(st.step);
                  onJumpStep(st.step);
                }}
                disabled={loading}
              >
                <span className="sui-step-time">{st.time}</span>
                <span className="sui-step-name">
                  <span>{st.emoji}</span>
                  <span>{st.label}</span>
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Optional Custom Sliders */}
      {showSliders && (
        <div className="sui-slider-grid">
          {disasterType === 'FLOOD' && (
            <>
              <div className="sui-slider-box">
                <label>
                  <span>🌧️ Rain</span>
                  <span>{rain} mm</span>
                </label>
                <input type="range" min={0} max={90} step={1} value={rain} onChange={(e) => setRain(Number(e.target.value))} />
              </div>
              <div className="sui-slider-box">
                <label>
                  <span>💧 Water Level</span>
                  <span>{water} m</span>
                </label>
                <input type="range" min={0.5} max={5.5} step={0.1} value={water} onChange={(e) => setWater(Number(e.target.value))} />
              </div>
              <div className="sui-slider-box">
                <label>
                  <span>🌱 Wet Soil</span>
                  <span>{soil}%</span>
                </label>
                <input type="range" min={10} max={100} step={1} value={soil} onChange={(e) => setSoil(Number(e.target.value))} />
              </div>
            </>
          )}

          {disasterType === 'LANDSLIDE' && (
            <>
              <div className="sui-slider-box">
                <label>
                  <span>🌧️ Rain</span>
                  <span>{rain} mm</span>
                </label>
                <input type="range" min={0} max={80} step={1} value={rain} onChange={(e) => setRain(Number(e.target.value))} />
              </div>
              <div className="sui-slider-box">
                <label>
                  <span>📐 Slope Tilt</span>
                  <span>{tilt}°</span>
                </label>
                <input type="range" min={0} max={6} step={0.1} value={tilt} onChange={(e) => setTilt(Number(e.target.value))} />
              </div>
              <div className="sui-slider-box">
                <label>
                  <span>🌱 Wet Soil</span>
                  <span>{soil}%</span>
                </label>
                <input type="range" min={20} max={100} step={1} value={soil} onChange={(e) => setSoil(Number(e.target.value))} />
              </div>
            </>
          )}

          {disasterType === 'EARTHQUAKE' && (
            <div className="sui-slider-box">
              <label>
                <span>⚡ Ground Shake</span>
                <span>{shake} g</span>
              </label>
              <input type="range" min={0.01} max={0.45} step={0.01} value={shake} onChange={(e) => setShake(Number(e.target.value))} />
            </div>
          )}

          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <button
              type="button"
              className="sui-btn sui-btn-primary"
              style={{ width: '100%' }}
              onClick={applyCustom}
              disabled={loading}
            >
              Test values
            </button>
          </div>
        </div>
      )}
    </section>
  );
};
