import React, { useState } from 'react';
import type { LocationItem } from '../../data/indiaLocations';
import type { MonitoredLocation, ActiveEvent } from '../../types/dashboard';
import type { DisasterType } from '../../api/types';
import type { CustomScenarioParams } from '../../hooks/useDisasterData';
import { SimpleTrendChart } from '../common/SimpleTrendChart';
import { ClientSimulationBar } from '../demo/ClientSimulationBar';
import { SensorDiagnosticsModal } from '../demo/SensorDiagnosticsModal';

export interface OverviewPageProps {
  locationItem: LocationItem;
  monitoredLocation?: MonitoredLocation | null;
  activeEvents: ActiveEvent[];
  onOpenSensorDetails: (sensorName?: string) => void;
  onOpenAlertsTab: () => void;
  onChangeLocationClick: () => void;

  // Simulation Showcase Controls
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
  onOpenSensorDetails,
  onOpenAlertsTab,
  onChangeLocationClick,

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
  const [showRiskWhy, setShowRiskWhy] = useState(false);
  const [showAdvancedTech, setShowAdvancedTech] = useState(false);
  const [showPredictionDetails, setShowPredictionDetails] = useState(false);
  const [isDiagnosticsModalOpen, setIsDiagnosticsModalOpen] = useState(false);
  const [diagnosticsTab, setDiagnosticsTab] = useState<'sensors' | 'emergency'>('sensors');

  const handleOpenDiagnostics = (tab: 'sensors' | 'emergency' = 'sensors') => {
    setDiagnosticsTab(tab);
    setIsDiagnosticsModalOpen(true);
  };

  // Derive risk state
  const severity = monitoredLocation?.severity || locationItem.risk || 'SAFE';
  const riskClass = severity.toLowerCase() as 'safe' | 'watch' | 'warning' | 'critical';

  // Sensor values (from monitoredLocation if present, otherwise locationItem)
  const sensors = monitoredLocation?.sensors || [];
  const rainSensor = sensors.find((s) => s.parameterKey === 'rainfall');
  const waterSensor = sensors.find((s) => s.parameterKey === 'water_level');
  const soilSensor = sensors.find((s) => s.parameterKey === 'soil_moisture');

  const rainVal = rainSensor ? rainSensor.currentValue : locationItem.rainfall;
  const rainUnit = rainSensor ? rainSensor.unit : 'mm';
  const rainTrend = rainSensor ? (rainSensor.trend === 'RISING' ? '↑ Rising' : 'Normal') : 'Normal';

  const waterVal = waterSensor ? waterSensor.currentValue : locationItem.waterLevel;
  const waterUnit = waterSensor ? waterSensor.unit : 'm';
  const waterTrend = waterSensor ? (waterSensor.trend === 'RISING' ? '↑ Rising' : 'Normal') : 'Normal';

  const soilVal = soilSensor ? soilSensor.currentValue : locationItem.soilMoisture;
  const soilUnit = soilSensor ? soilSensor.unit : '%';
  const soilTrend = soilSensor ? (soilSensor.currentValue > 60 ? 'High' : 'Normal') : 'Normal';

  // 24h Trend Chart data points
  const trendHistory = waterSensor?.history && waterSensor.history.length >= 3
    ? waterSensor.history.map((val, idx) => ({
        timeLabel: `${idx * 4}h ago`,
        value: Number(val.toFixed(1)),
      }))
    : [
        { timeLabel: '20h ago', value: 1.0 },
        { timeLabel: '16h ago', value: 1.1 },
        { timeLabel: '12h ago', value: 1.1 },
        { timeLabel: '8h ago', value: 1.2 },
        { timeLabel: '4h ago', value: Number((waterVal * 0.95).toFixed(1)) },
        { timeLabel: 'Now', value: waterVal },
      ];

  // Microcopy generation
  const getRiskTitle = () => {
    switch (severity) {
      case 'CRITICAL': return 'CRITICAL';
      case 'WARNING': return 'WARNING';
      case 'WATCH': return 'WATCH';
      case 'SAFE':
      default: return 'SAFE';
    }
  };

  const getRiskSubtitle = () => {
    switch (severity) {
      case 'CRITICAL': return 'High risk detected. Immediate pre-disaster evacuation window.';
      case 'WARNING': return 'Risk increasing. Water level and rainfall crossed safety thresholds.';
      case 'WATCH': return 'Moderate risk. Early advisory uptick detected across sensors.';
      case 'SAFE':
      default: return 'Low risk. Everything looks normal across all hydrological sensors.';
    }
  };

  const getRecommendedAction = () => {
    switch (severity) {
      case 'CRITICAL':
        return {
          title: 'Critical Hazard Warning Active',
          text: 'Flood or slope hazard risk is high. Prepare for possible evacuation and monitor local emergency advisories.',
          icon: '🔴',
          styleClass: 'critical',
        };
      case 'WARNING':
        return {
          title: 'Risk Increasing',
          text: 'Water level is rising rapidly. Recommended: Keep monitoring the area, clear flood drainage, and stay alert.',
          icon: '🟠',
          styleClass: 'warning',
        };
      case 'WATCH':
        return {
          title: 'Moderate Risk Advisory',
          text: 'Early sensor variance detected. Recommended: Continue monitoring the catchment area.',
          icon: '🟡',
          styleClass: 'watch',
        };
      case 'SAFE':
      default:
        return {
          title: 'Everything looks normal',
          text: 'Continue regular monitoring. No immediate action required.',
          icon: '🟢',
          styleClass: 'safe',
        };
    }
  };

  const action = getRecommendedAction();

  // Active alerts filtered for this location
  const locationAlerts = activeEvents.filter(
    (ev) => ev.locationId === locationItem.id || ev.locationName.toLowerCase().includes(locationItem.name.toLowerCase())
  );

  return (
    <div className="ps-main-container">
      {/* 1. Header Location Breadcrumb & Live Time */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          marginBottom: '16px',
          flexWrap: 'wrap',
          gap: '8px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <h1 style={{ fontSize: '22px', fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
            📍 {locationItem.name}, {locationItem.state}
          </h1>
          <button
            type="button"
            className="ps-btn-text"
            style={{ fontSize: '13px', fontWeight: 600 }}
            onClick={onChangeLocationClick}
          >
            Change Location
          </button>
        </div>

        <div style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
          Updated just now • Real-time telemetry
        </div>
      </div>

      {/* 2. LIVE CLIENT SIMULATION SHOWCASE BAR (For Every Region Selected) */}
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
        onOpenDiagnostics={() => handleOpenDiagnostics('sensors')}
        loading={actionLoading}
      />

      {/* 2.1 VERY CRITICAL EMERGENCY PROTOCOL BANNER (Prominently displayed when risk is CRITICAL) */}
      {severity === 'CRITICAL' && (
        <div
          style={{
            padding: '16px 20px',
            borderRadius: 'var(--radius-lg)',
            backgroundColor: '#fef2f2',
            border: '2px solid #ef4444',
            marginBottom: '16px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: '14px',
            boxShadow: '0 4px 16px rgba(239, 68, 68, 0.14)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
            <span style={{ fontSize: '30px' }}>🚨</span>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                <strong style={{ fontSize: '15px', color: '#b91c1c', letterSpacing: '0.01em' }}>
                  VERY CRITICAL HAZARD ACTIVE IN {locationItem.name.toUpperCase()}
                </strong>
                <span
                  style={{
                    padding: '2px 8px',
                    borderRadius: '4px',
                    backgroundColor: '#ef4444',
                    color: '#ffffff',
                    fontSize: '11px',
                    fontWeight: 800,
                  }}
                >
                  IMMEDIATE ACTION REQUIRED
                </span>
              </div>
              <p style={{ fontSize: '13px', color: '#7f1d1d', margin: '4px 0 0 0', lineHeight: 1.45 }}>
                Sensor thresholds severely breached ({rainVal}mm rain, {waterVal}m water, {soilVal}% soil). 
                Immediate pre-disaster intervention window: <strong>&lt; 30–45 minutes</strong>.
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <button
              type="button"
              className="ps-btn"
              style={{
                backgroundColor: '#ef4444',
                color: '#ffffff',
                fontWeight: 700,
                fontSize: '13px',
                padding: '8px 16px',
                border: 'none',
                boxShadow: '0 2px 8px rgba(239, 68, 68, 0.3)',
                cursor: 'pointer',
              }}
              onClick={() => handleOpenDiagnostics('emergency')}
            >
              View Necessary Actions &amp; Directives 🚨 →
            </button>

            <button
              type="button"
              className="ps-btn"
              style={{
                backgroundColor: '#ffffff',
                color: '#b91c1c',
                border: '1.5px solid #fecaca',
                fontSize: '13px',
                padding: '8px 14px',
                fontWeight: 600,
                cursor: 'pointer',
              }}
              onClick={() => handleOpenDiagnostics('sensors')}
            >
              Detailed Sensor Explanation 🔍
            </button>
          </div>
        </div>
      )}

      {/* 3. Hero Current Risk Card (Simple on surface, progressive disclosure) */}
      <div className={`ps-risk-hero ${riskClass}`}>
        <div className="ps-risk-top">
          <div className="ps-risk-badge-group">
            <span className={`ps-risk-dot ${riskClass}`} />
            <div>
              <div className="ps-risk-label">{getRiskTitle()}</div>
              <div className="ps-risk-subtext">{getRiskSubtitle()}</div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            {severity === 'CRITICAL' && (
              <button
                type="button"
                className="ps-btn"
                style={{
                  backgroundColor: '#ef4444',
                  color: '#ffffff',
                  fontSize: '12px',
                  padding: '5px 12px',
                  fontWeight: 700,
                  border: 'none',
                  cursor: 'pointer',
                }}
                onClick={() => handleOpenDiagnostics('emergency')}
              >
                🚨 Emergency Directives
              </button>
            )}

            <button
              type="button"
              className="ps-details-toggle"
              style={{
                borderColor: severity !== 'NORMAL' ? 'var(--risk-warning)' : 'transparent',
                fontWeight: 700,
              }}
              onClick={() => handleOpenDiagnostics('sensors')}
            >
              <span>🔍 Sensor Diagnostics &amp; Warnings ▼</span>
            </button>

            <button
              type="button"
              className="ps-details-toggle"
              onClick={() => setShowRiskWhy(!showRiskWhy)}
              aria-expanded={showRiskWhy}
            >
              <span>{showRiskWhy ? 'Hide Reason ▲' : 'Why this status? ▼'}</span>
            </button>
          </div>
        </div>

        {/* Progressive Disclosure: Why is the risk increasing / safe */}
        {showRiskWhy && (
          <div className="ps-details-drawer">
            <div style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-primary)' }}>
              Environmental Status Breakdown
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '10px' }}>
              <div style={{ padding: '10px 12px', borderRadius: 'var(--radius-sm)', backgroundColor: 'var(--bg-card)' }}>
                <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>🌧 Rainfall</div>
                <div style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-primary)' }}>
                  {rainTrend === '↑ Rising' ? 'Increasing' : 'Normal'}
                </div>
              </div>

              <div style={{ padding: '10px 12px', borderRadius: 'var(--radius-sm)', backgroundColor: 'var(--bg-card)' }}>
                <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>💧 Water Level</div>
                <div style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-primary)' }}>
                  {waterTrend === '↑ Rising' ? 'Rising' : 'Normal'}
                </div>
              </div>

              <div style={{ padding: '10px 12px', borderRadius: 'var(--radius-sm)', backgroundColor: 'var(--bg-card)' }}>
                <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>🌱 Soil Moisture</div>
                <div style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-primary)' }}>
                  {soilTrend}
                </div>
              </div>
            </div>

            {/* Advanced Technical Details Toggle */}
            <div style={{ marginTop: '6px' }}>
              <button
                type="button"
                style={{ fontSize: '12px', color: 'var(--text-muted)', textDecoration: 'underline' }}
                onClick={() => setShowAdvancedTech(!showAdvancedTech)}
              >
                {showAdvancedTech ? 'Hide Advanced Details ▲' : 'Advanced Details ▼'}
              </button>

              {showAdvancedTech && (
                <div className="ps-advanced-section">
                  <div>Site ID: {locationItem.siteId}</div>
                  <div>State Classification: {monitoredLocation?.rawResult?.state_assessment?.state || 'S0'}</div>
                  <div>Evidence Coverage: {monitoredLocation?.evidenceCoverage || 100}%</div>
                  <div>Anomalies Tripped: {monitoredLocation?.anomalyCount || 0}</div>
                  <div>Rationale: {monitoredLocation?.explanation || 'All hydrological parameters within nominal bounds.'}</div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* 4. Recommended Action Card (Prediction → Risk → Action) */}
      <div className={`ps-action-card ${action.styleClass}`}>
        <span className="ps-action-icon">{action.icon}</span>
        <div style={{ flex: 1 }}>
          <div className="ps-action-title">{action.title}</div>
          <div className="ps-action-desc">{action.text}</div>
        </div>
        {severity === 'CRITICAL' && (
          <button
            type="button"
            className="ps-btn ps-btn-primary"
            style={{
              backgroundColor: '#ef4444',
              borderColor: '#ef4444',
              fontSize: '12.5px',
              padding: '6px 14px',
              whiteSpace: 'nowrap',
              fontWeight: 700,
            }}
            onClick={() => handleOpenDiagnostics('emergency')}
          >
            Necessary Actions SOP 🚨 →
          </button>
        )}
      </div>

      {/* 5. Essential Sensor Values (Small number of visible cards - 3 cards) */}
      <div style={{ marginBottom: '12px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
          <h2 style={{ fontSize: '16px', fontWeight: 700, color: 'var(--text-primary)' }}>
            Key Environmental Measurements
          </h2>
          <button
            type="button"
            className="ps-btn-text"
            style={{ fontSize: '12.5px', padding: 0 }}
            onClick={() => handleOpenDiagnostics('sensors')}
          >
            Inspect sensor triggers &amp; thresholds →
          </button>
        </div>

        <div className="ps-sensors-grid">
          {/* Card 1: Rainfall */}
          <div className="ps-sensor-card" onClick={() => onOpenSensorDetails('rainfall')}>
            <div className="ps-sensor-header">
              <div className="ps-sensor-title-group">
                <span className="ps-sensor-icon">🌧</span>
                <span className="ps-sensor-name">Rainfall</span>
              </div>
              <span className="ps-details-toggle" style={{ fontSize: '11px', padding: '3px 7px' }}>
                Details ▼
              </span>
            </div>
            <div className="ps-sensor-value-group">
              <span className="ps-sensor-value">{rainVal}</span>
              <span className="ps-sensor-unit">{rainUnit}</span>
            </div>
            <div className="ps-sensor-status-row">
              <span className="ps-text-muted" style={{ fontSize: '12.5px' }}>Past 1 hour</span>
              <span className={`ps-trend-pill ${rainTrend === '↑ Rising' ? 'rising' : 'normal'}`}>
                {rainTrend}
              </span>
            </div>
          </div>

          {/* Card 2: Water Level */}
          <div className="ps-sensor-card" onClick={() => onOpenSensorDetails('water_level')}>
            <div className="ps-sensor-header">
              <div className="ps-sensor-title-group">
                <span className="ps-sensor-icon">💧</span>
                <span className="ps-sensor-name">Water Level</span>
              </div>
              <span className="ps-details-toggle" style={{ fontSize: '11px', padding: '3px 7px' }}>
                Details ▼
              </span>
            </div>
            <div className="ps-sensor-value-group">
              <span className="ps-sensor-value">{waterVal}</span>
              <span className="ps-sensor-unit">{waterUnit}</span>
            </div>
            <div className="ps-sensor-status-row">
              <span className="ps-text-muted" style={{ fontSize: '12.5px' }}>River &amp; Drainage Stage</span>
              <span className={`ps-trend-pill ${waterTrend === '↑ Rising' ? 'rising' : 'normal'}`}>
                {waterTrend}
              </span>
            </div>
          </div>

          {/* Card 3: Soil Moisture */}
          <div className="ps-sensor-card" onClick={() => onOpenSensorDetails('soil_moisture')}>
            <div className="ps-sensor-header">
              <div className="ps-sensor-title-group">
                <span className="ps-sensor-icon">🌱</span>
                <span className="ps-sensor-name">Soil Moisture</span>
              </div>
              <span className="ps-details-toggle" style={{ fontSize: '11px', padding: '3px 7px' }}>
                Details ▼
              </span>
            </div>
            <div className="ps-sensor-value-group">
              <span className="ps-sensor-value">{soilVal}</span>
              <span className="ps-sensor-unit">{soilUnit}</span>
            </div>
            <div className="ps-sensor-status-row">
              <span className="ps-text-muted" style={{ fontSize: '12.5px' }}>Highland Saturation</span>
              <span className={`ps-trend-pill ${soilTrend === 'High' ? 'rising' : 'normal'}`}>
                {soilTrend}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* 6. Two-Column Row: Next 6 Hours & Single Trend Chart */}
      <div className="ps-two-col-row">
        {/* Next 6 Hours Prediction */}
        <div className="ps-prediction-card">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px' }}>
            <h3 className="ps-card-title" style={{ margin: 0 }}>
              <span>🔮</span>
              <span>Next 6 Hours</span>
            </h3>
            <button
              type="button"
              className="ps-details-toggle"
              style={{ fontSize: '12px' }}
              onClick={() => setShowPredictionDetails(!showPredictionDetails)}
            >
              {showPredictionDetails ? 'Hide Details ▲' : 'Details ▼'}
            </button>
          </div>

          <ul className="ps-prediction-list">
            <li className="ps-prediction-item">
              <span className="ps-prediction-bullet">🌧</span>
              <span>
                {rainTrend === '↑ Rising'
                  ? 'Rainfall may increase over the next 2 hours.'
                  : 'Rainfall is expected to remain stable.'}
              </span>
            </li>
            <li className="ps-prediction-item">
              <span className="ps-prediction-bullet">💧</span>
              <span>
                {waterTrend === '↑ Rising'
                  ? 'Water level may rise along primary catchment channels.'
                  : 'Water level expected to remain within safe bounds.'}
              </span>
            </li>
            <li className="ps-prediction-item">
              <span className="ps-prediction-bullet">⚠️</span>
              <span>
                {severity === 'SAFE'
                  ? 'Overall risk is expected to remain low.'
                  : severity === 'CRITICAL'
                  ? 'Critical hazard conditions active. Immediate protective measures required.'
                  : 'Risk may continue to increase if rainfall persists.'}
              </span>
            </li>
          </ul>

          {showPredictionDetails && (
            <div className="ps-details-drawer">
              <div style={{ fontSize: '12.5px', color: 'var(--text-secondary)' }}>
                Estimated Action Window: ~45–90 minutes • Confidence: High • Predictive Model: Hydro-Temporal Ensemble
              </div>
            </div>
          )}
        </div>

        {/* Single Trend Chart: 24h Risk / Water Level Trend */}
        <div className="ps-prediction-card">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
            <h3 className="ps-card-title" style={{ margin: 0 }}>
              <span>📈</span>
              <span>Water Level Trend</span>
            </h3>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Last 24 Hours</span>
          </div>

          <SimpleTrendChart
            data={trendHistory}
            color={severity === 'CRITICAL' ? '#ef4444' : severity === 'WARNING' ? '#f97316' : '#10b981'}
            height={125}
            unit="m"
          />
        </div>
      </div>

      {/* 7. Active Alerts Section (Compact preview, not a huge table) */}
      <div className="ps-alerts-summary-card">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px' }}>
          <h3 className="ps-card-title" style={{ margin: 0 }}>
            <span>🔔</span>
            <span>
              {locationAlerts.length > 0 ? `${locationAlerts.length} Active Alerts` : 'Active Alerts'}
            </span>
          </h3>

          <button
            type="button"
            className="ps-btn ps-btn-text"
            onClick={onOpenAlertsTab}
          >
            View all alerts →
          </button>
        </div>

        {locationAlerts.length === 0 ? (
          <div style={{ padding: '16px 0', display: 'flex', alignItems: 'center', gap: '12px' }}>
            <span style={{ fontSize: '24px' }}>🟢</span>
            <div>
              <div style={{ fontSize: '14.5px', fontWeight: 600, color: 'var(--text-primary)' }}>
                No active alerts in {locationItem.name}
              </div>
              <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
                All sensor measurements within nominal safety thresholds.
              </div>
            </div>
          </div>
        ) : (
          locationAlerts.slice(0, 2).map((alert) => (
            <div key={alert.id} className="ps-alert-item">
              <div className="ps-alert-item-left">
                <span style={{ fontSize: '20px' }}>⚠️</span>
                <div>
                  <div className="ps-alert-item-title">{alert.status} - {alert.summary}</div>
                  <div className="ps-alert-item-meta">{alert.locationName} • Updated {alert.updatedAt}</div>
                </div>
              </div>
              <span
                className="ps-trend-pill"
                style={{
                  backgroundColor: alert.severity === 'CRITICAL' ? 'var(--risk-critical-bg)' : 'var(--risk-warning-bg)',
                  color: alert.severity === 'CRITICAL' ? 'var(--risk-critical-text)' : 'var(--risk-warning-text)',
                }}
              >
                {alert.severity}
              </span>
            </div>
          ))
        )}
      </div>

      {/* 8. SENSOR DIAGNOSTICS & WARNING EXPLANATION MODAL */}
      <SensorDiagnosticsModal
        isOpen={isDiagnosticsModalOpen}
        onClose={() => setIsDiagnosticsModalOpen(false)}
        locationItem={locationItem}
        monitoredLocation={monitoredLocation}
        currentStep={simStep}
        disasterType={simDisasterType}
        initialTab={diagnosticsTab}
      />
    </div>
  );
};
