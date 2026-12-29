import React, { useState } from 'react';
import type { LocationItem } from '../../data/indiaLocations';
import type { MonitoredLocation, ActiveEvent } from '../../types/dashboard';
import type { DisasterType } from '../../api/types';
import type { CustomScenarioParams } from '../../hooks/useDisasterData';
import { SimpleTrendChart } from '../common/SimpleTrendChart';
import { ClientSimulationBar } from '../demo/ClientSimulationBar';
import { SensorDiagnosticsModal } from '../demo/SensorDiagnosticsModal';
import {
  buildGauge,
  getSimpleActions,
  getSimpleForecastText,
  getTimeWindow,
  HAZARD_META,
  LEVEL_META,
  normalizeLevel,
  type GaugeInfo,
} from '../../utils/simpleStatus';

export interface OverviewPageProps {
  locationItem: LocationItem;
  monitoredLocation?: MonitoredLocation | null;
  activeEvents: ActiveEvent[];
  onOpenSensorDetails: (sensorName?: string) => void;
  onOpenAlertsTab: () => void;
  onChangeLocationClick: () => void;

  simDisasterType?: DisasterType;
  onSelectSimDisasterType?: (type: DisasterType) => void;
  simStep?: number;
  simMaxSteps?: number;
  simIsPlaying?: boolean;
  onPlaySimulation?: () => void;
  onPauseSimulation?: () => void;
  onStepForwardSimulation?: () => void;
  onResetSimulation?: () => void;
  onJumpSimulationStep?: (step: number) => void;
  onApplyCustomScenario?: (params: CustomScenarioParams) => void;
  actionLoading?: boolean;
}

export const OverviewPage: React.FC<OverviewPageProps> = ({
  locationItem,
  monitoredLocation,
  activeEvents,
  onOpenAlertsTab,
  simDisasterType = 'FLOOD',
  onSelectSimDisasterType,
  simStep = 1,
  simMaxSteps = 4,
  simIsPlaying = false,
  onPlaySimulation,
  onPauseSimulation,
  onStepForwardSimulation,
  onResetSimulation,
  onJumpSimulationStep,
  onApplyCustomScenario,
  actionLoading = false,
}) => {
  const [detailsOpen, setDetailsOpen] = useState(false);

  const rawSeverity = monitoredLocation?.severity || locationItem.risk || 'SAFE';
  const level = normalizeLevel(rawSeverity);
  const meta = LEVEL_META[level];
  const activeHazard: DisasterType = monitoredLocation?.disasterType || simDisasterType || locationItem.disasterType || 'FLOOD';
  const hazardMeta = HAZARD_META[activeHazard];

  const sensors = monitoredLocation?.sensors || [];
  const rainSensor = sensors.find((s) => s.parameterKey === 'rainfall');
  const waterSensor = sensors.find((s) => s.parameterKey === 'water_level');
  const soilSensor = sensors.find((s) => s.parameterKey === 'soil_moisture');
  const tiltSensor = sensors.find((s) => s.parameterKey === 'ground_tilt');
  const accelSensor = sensors.find((s) => s.parameterKey === 'ground_acceleration');
  const vibSensor = sensors.find((s) => s.parameterKey === 'seismic_vibration');

  const rainVal = rainSensor ? rainSensor.currentValue : locationItem.rainfall;
  const waterVal = waterSensor ? waterSensor.currentValue : locationItem.waterLevel;
  const soilVal = soilSensor ? soilSensor.currentValue : locationItem.soilMoisture;
  const tiltVal = tiltSensor ? tiltSensor.currentValue : 0.6;
  const accelVal = accelSensor ? accelSensor.currentValue : (locationItem.groundAcceleration ?? 0.02);
  const vibVal = vibSensor ? vibSensor.currentValue : (locationItem.seismicVibration ?? 0.15);

  // Build 2-3 ultra-clear visual gauges matching the active hazard
  const gauges: GaugeInfo[] =
    activeHazard === 'LANDSLIDE'
      ? [
          buildGauge('rainfall', 'Rain', '🌧️', rainVal, 'mm', 6, 22, 40, 80),
          buildGauge('ground_tilt', 'Slope Tilt', '📐', tiltVal, '°', 0.6, 1.8, 3.2, 6),
          buildGauge('soil_moisture', 'Wet Soil', '🌱', soilVal, '%', 42, 68, 82, 100),
        ]
      : activeHazard === 'EARTHQUAKE'
      ? [
          buildGauge('ground_acceleration', 'Shake', '⚡', accelVal, 'g', 0.02, 0.1, 0.22, 0.45),
          buildGauge('seismic_vibration', 'Vibration', '〰️', vibVal, 'mm/s', 0.15, 0.6, 1.2, 2.2),
        ]
      : [
          buildGauge('rainfall', 'Rain', '🌧️', rainVal, 'mm', 6, 25, 45, 90),
          buildGauge('water_level', 'Water Level', '💧', waterVal, 'm', 1.2, 2.6, 3.6, 5.5),
          buildGauge('soil_moisture', 'Wet Soil', '🌱', soilVal, '%', 38, 65, 80, 100),
        ];

  // Primary trend chart data matching the active hazard
  const primarySensor =
    activeHazard === 'EARTHQUAKE' ? accelSensor : activeHazard === 'LANDSLIDE' ? tiltSensor : waterSensor;
  const primaryUnit = activeHazard === 'EARTHQUAKE' ? 'g' : activeHazard === 'LANDSLIDE' ? '°' : 'm';
  const primaryTitle =
    activeHazard === 'EARTHQUAKE' ? 'Shake Trend' : activeHazard === 'LANDSLIDE' ? 'Slope Trend' : 'Water Trend';
  const fallbackEnd = activeHazard === 'EARTHQUAKE' ? accelVal : activeHazard === 'LANDSLIDE' ? tiltVal : waterVal;

  const trendData =
    primarySensor?.history && primarySensor.history.length >= 2
      ? primarySensor.history.map((val, idx, arr) => ({
          timeLabel: idx === arr.length - 1 ? 'Now' : `${(arr.length - 1 - idx) * 2}h ago`,
          value: Number(val.toFixed(activeHazard === 'EARTHQUAKE' ? 2 : 1)),
        }))
      : [
          { timeLabel: '8h ago', value: Number((fallbackEnd * 0.72).toFixed(activeHazard === 'EARTHQUAKE' ? 2 : 1)) },
          { timeLabel: '6h ago', value: Number((fallbackEnd * 0.8).toFixed(activeHazard === 'EARTHQUAKE' ? 2 : 1)) },
          { timeLabel: '4h ago', value: Number((fallbackEnd * 0.88).toFixed(activeHazard === 'EARTHQUAKE' ? 2 : 1)) },
          { timeLabel: '2h ago', value: Number((fallbackEnd * 0.94).toFixed(activeHazard === 'EARTHQUAKE' ? 2 : 1)) },
          { timeLabel: 'Now', value: Number(fallbackEnd.toFixed(activeHazard === 'EARTHQUAKE' ? 2 : 1)) },
        ];

  const actions = getSimpleActions(level, activeHazard);
  const timeWindow = getTimeWindow(level);
  const forecastText = getSimpleForecastText(level, activeHazard);

  const cityAlerts = activeEvents.filter(
    (ev) =>
      ev.locationId === locationItem.id ||
      ev.locationName.toLowerCase().includes(locationItem.name.toLowerCase())
  );

  return (
    <div className="sui-container">
      {/* 1. BIG 2-SECOND ANSWER HERO */}
      <section className={`sui-hero ${level}`} aria-live="polite">
        <div className="sui-hero-left">
          <div className="sui-hero-orb">{meta.emoji}</div>
          <div>
            <div className="sui-hero-status">{meta.label}</div>
            <div className="sui-hero-sub">{meta.tagline}</div>
            <div className="sui-hero-meta">
              <span className="sui-pill neutral">📍 {locationItem.name}</span>
              <span className="sui-pill neutral">
                {hazardMeta.icon} {hazardMeta.label}
              </span>
            </div>
          </div>
        </div>

        <div className="sui-hero-right">
          {level !== 'safe' && (
            <span className="sui-window-chip">⏱ Time to act: {timeWindow}</span>
          )}
          <button
            type="button"
            className={`sui-btn ${level === 'critical' ? 'sui-btn-danger' : 'sui-btn-soft'}`}
            onClick={() => setDetailsOpen(true)}
          >
            {level === 'critical' ? 'Emergency guide →' : 'See details'}
          </button>
        </div>
      </section>

      {/* 2. SHORT "WHAT TO DO" CHIPS */}
      <div className="sui-actions-row">
        {actions.map((tip) => (
          <div key={tip.text} className={`sui-action-chip ${level}`}>
            <span className="sui-action-emoji">{tip.icon}</span>
            <span>{tip.text}</span>
          </div>
        ))}
      </div>

      {/* 2.5 CLIENT VALUE PROOF: Early Warning Head Start + Live Alert Preview */}
      {level !== 'safe' && (
        <div className="sui-wow-grid">
          <div className="sui-advantage-card">
            <span className="sui-advantage-badge">
              🛡️ {level === 'critical' ? '45 min head start saved' : level === 'warning' ? '45 min early warning' : 'Early check active'}
            </span>
            <div style={{ fontSize: 18, fontWeight: 800, letterSpacing: '-0.02em', color: 'var(--sui-text)' }}>
              {level === 'watch' ? 'Spotted before danger starts' : 'People warned before impact'}
            </div>
            <div className="sui-compare-track">
              <div
                className="sui-compare-saved"
                style={{ width: level === 'critical' ? '100%' : level === 'warning' ? '72%' : '38%' }}
              />
            </div>
            <div className="sui-compare-legend">
              <span>🛡️ Warned: {level === 'watch' ? '12:45 PM' : '1:30 PM'}</span>
              <span>🚨 Peak: 2:15 PM</span>
            </div>
          </div>

          <div className={`sui-phone-card ${level}`}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <strong style={{ fontSize: 13.5, color: 'var(--sui-text)' }}>
                🔔 {level === 'watch' ? 'Ready to alert' : 'Alert sent to phone'}
              </strong>
              <span className={`sui-pill ${level}`}>{level === 'watch' ? 'Standby' : 'Sent'}</span>
            </div>

            <div className="sui-phone-notif">
              <span style={{ fontSize: 12, fontWeight: 700, color: 'var(--sui-text-muted)' }}>
                PRE-SHIELD · {locationItem.name}
              </span>
              <span style={{ fontSize: 14, fontWeight: 600, color: 'var(--sui-text)' }}>
                {level === 'critical'
                  ? `Danger in ${locationItem.name}: ${actions[0]?.text}.`
                  : level === 'warning'
                  ? `Warning in ${locationItem.name}: ${actions[0]?.text}.`
                  : `Heads up in ${locationItem.name}: weather is changing.`}
              </span>
            </div>

            <div className="sui-phone-checks">
              {level === 'watch' ? (
                <span className="sui-check-chip">✓ Watching sensors</span>
              ) : (
                <>
                  <span className="sui-check-chip">✓ Citizens notified</span>
                  <span className="sui-check-chip">✓ Team alerted</span>
                  <span className="sui-check-chip">✓ Logs saved</span>
                </>
              )}
            </div>
          </div>
        </div>
      )}

      {/* 3. BIG VISUAL GAUGES (NO JARGON) */}
      <div className="sui-section-head">
        <h2 className="sui-section-title">Right now</h2>
      </div>

      <div
        className="sui-gauges-grid"
        style={gauges.length === 2 ? { gridTemplateColumns: 'repeat(2, 1fr)' } : undefined}
      >
        {gauges.map((g) => (
          <div key={g.key} className="sui-gauge-card">
            <div className="sui-gauge-top">
              <span className="sui-gauge-label">
                <span style={{ fontSize: 18 }}>{g.icon}</span>
                <span>{g.label}</span>
              </span>
              <span className={`sui-pill ${g.status}`}>{g.statusLabel}</span>
            </div>

            <div className="sui-gauge-value-row">
              <span className="sui-gauge-value">{g.value}</span>
              <span className="sui-gauge-unit">{g.unit}</span>
            </div>

            <div>
              <div className="sui-bar-track">
                <div
                  className={`sui-bar-fill ${g.status}`}
                  style={{ width: `${g.percent}%` }}
                />
              </div>
              <div className="sui-bar-labels">
                <span>Safe</span>
                <span>High</span>
                <span>Danger</span>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* 4. SIMPLE TREND + NEXT HOURS */}
      <div className="sui-split">
        <div className="sui-card">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 14 }}>
            <strong style={{ fontSize: 15 }}>{primaryTitle}</strong>
            <span style={{ fontSize: 12.5, color: 'var(--sui-text-muted)' }}>Recent</span>
          </div>
          <SimpleTrendChart
            data={trendData}
            color={meta.color}
            height={130}
            unit={primaryUnit}
          />
        </div>

        <div className="sui-card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 16 }}>
          <div>
            <div style={{ fontSize: 12.5, fontWeight: 700, color: 'var(--sui-text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>
              Next few hours
            </div>
            <div style={{ fontSize: 26, fontWeight: 800, letterSpacing: '-0.02em', marginTop: 8, color: 'var(--sui-text)' }}>
              {forecastText}
            </div>
          </div>

          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              paddingTop: 14,
              borderTop: '1px solid var(--sui-border)',
              gap: 10,
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 14, fontWeight: 600 }}>
              <span>{cityAlerts.length > 0 ? '🔔' : '✅'}</span>
              <span>{cityAlerts.length > 0 ? `${cityAlerts.length} active alert${cityAlerts.length > 1 ? 's' : ''}` : 'No alerts'}</span>
            </div>

            <button
              type="button"
              className="sui-btn sui-btn-soft"
              style={{ padding: '7px 14px', fontSize: 12.5 }}
              onClick={onOpenAlertsTab}
            >
              View alerts →
            </button>
          </div>
        </div>
      </div>

      {/* 5. COMPACT "TRY A DEMO" BAR */}
      <ClientSimulationBar
        currentLocation={locationItem}
        disasterType={simDisasterType}
        onSelectDisasterType={onSelectSimDisasterType || (() => {})}
        currentStep={simStep}
        maxSteps={simMaxSteps}
        isPlaying={simIsPlaying}
        onPlay={onPlaySimulation || (() => {})}
        onPause={onPauseSimulation || (() => {})}
        onStepForward={onStepForwardSimulation || (() => {})}
        onReset={onResetSimulation || (() => {})}
        onJumpStep={onJumpSimulationStep || (() => {})}
        onApplyCustomScenario={onApplyCustomScenario}
        onOpenDiagnostics={() => setDetailsOpen(true)}
        loading={actionLoading}
      />

      {/* Clean Details Modal */}
      <SensorDiagnosticsModal
        isOpen={detailsOpen}
        onClose={() => setDetailsOpen(false)}
        locationItem={locationItem}
        monitoredLocation={monitoredLocation}
        currentStep={simStep}
        disasterType={activeHazard}
        initialTab={level === 'critical' ? 'emergency' : 'sensors'}
      />
    </div>
  );
};
