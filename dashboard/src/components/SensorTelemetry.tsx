import React from 'react';
import type { Observation, PipelineResult, ParameterType, DisasterType } from '../api/types';
import { TelemetryChart } from './TelemetryCharts';

interface SensorTelemetryProps {
  result: PipelineResult | null;
  historyObservations?: Observation[];
  disasterType?: DisasterType;
}

interface SensorConfig {
  parameter: ParameterType;
  displayName: string;
  unit: string;
  icon: string;
  accentColor: string;
}

const FLOOD_SENSORS: SensorConfig[] = [
  {
    parameter: 'rainfall',
    displayName: 'Precipitation Rate',
    unit: 'mm/h',
    icon: '🌧️',
    accentColor: 'var(--sensor-rainfall)',
  },
  {
    parameter: 'water_level',
    displayName: 'River / Channel Level',
    unit: 'm',
    icon: '🌊',
    accentColor: 'var(--sensor-water)',
  },
  {
    parameter: 'soil_moisture',
    displayName: 'Soil Saturation',
    unit: '%',
    icon: '🌱',
    accentColor: 'var(--sensor-soil)',
  },
];

const LANDSLIDE_SENSORS: SensorConfig[] = [
  {
    parameter: 'rainfall',
    displayName: 'Precipitation Rate',
    unit: 'mm/h',
    icon: '🌧️',
    accentColor: 'var(--sensor-rainfall)',
  },
  {
    parameter: 'soil_moisture',
    displayName: 'Soil Saturation',
    unit: '%',
    icon: '🌱',
    accentColor: 'var(--sensor-soil)',
  },
  {
    parameter: 'ground_tilt',
    displayName: 'Slope Tilt Angle',
    unit: 'deg',
    icon: '📐',
    accentColor: 'var(--color-warning)',
  },
  {
    parameter: 'ground_displacement',
    displayName: 'Ground Displacement',
    unit: 'mm',
    icon: '🪨',
    accentColor: 'hsl(30, 80%, 55%)',
  },
];

const EARTHQUAKE_SENSORS: SensorConfig[] = [
  {
    parameter: 'ground_acceleration',
    displayName: 'Ground Acceleration',
    unit: 'g',
    icon: '⚡',
    accentColor: 'var(--color-danger)',
  },
  {
    parameter: 'seismic_vibration',
    displayName: 'Seismic Vibration',
    unit: 'mm/s',
    icon: '📡',
    accentColor: 'hsl(280, 70%, 60%)',
  },
  {
    parameter: 'ground_displacement',
    displayName: 'Ground Displacement',
    unit: 'mm',
    icon: '🪨',
    accentColor: 'hsl(30, 80%, 55%)',
  },
];

const DISASTER_LABEL: Record<DisasterType, string> = {
  FLOOD: '🌊 Flood Monitoring',
  LANDSLIDE: '⛰️ Landslide Monitoring',
  EARTHQUAKE: '🌍 Earthquake Monitoring',
};

function getSensorConfigs(disasterType: DisasterType): SensorConfig[] {
  if (disasterType === 'LANDSLIDE') return LANDSLIDE_SENSORS;
  if (disasterType === 'EARTHQUAKE') return EARTHQUAKE_SENSORS;
  return FLOOD_SENSORS;
}

export const SensorTelemetry: React.FC<SensorTelemetryProps> = ({
  result,
  historyObservations = [],
  disasterType = 'FLOOD',
}) => {
  const anomalyAssessments = result?.anomaly_assessments || [];
  const qualityAssessments = result?.quality_assessments || [];

  // Infer disaster type from result if available
  const activeDisasterType: DisasterType =
    (result?.disaster_type as DisasterType) || disasterType;
  const SENSOR_CONFIGS = getSensorConfigs(activeDisasterType);

  return (
    <div className="telemetry-section">
      <div className="section-header">
        <div>
          <h3 className="section-title">
            {DISASTER_LABEL[activeDisasterType]} — Multi-Sensor Telemetry &amp; Quality Scoring
          </h3>
          <p className="section-subtitle">
            Real-time physical observation streams, baseline envelopes, and statistical anomaly scores
            &nbsp;•&nbsp;
            <span className="font-mono" style={{ color: 'var(--color-accent)' }}>
              {SENSOR_CONFIGS.length} active sensor channel{SENSOR_CONFIGS.length !== 1 ? 's' : ''}
            </span>
          </p>
        </div>
      </div>

      {/* Sensor Cards Grid */}
      <div className="sensor-cards-grid">
        {SENSOR_CONFIGS.map((config) => {
          const anomaly = anomalyAssessments.find((a) => a.parameter === config.parameter);
          const feature =
            config.parameter === 'rainfall'
              ? result?.evidence_snapshot?.rainfall_feature
              : config.parameter === 'water_level'
              ? result?.evidence_snapshot?.water_level_feature
              : result?.evidence_snapshot?.soil_moisture_feature;

          const matchingObs = historyObservations.filter((o) => o.parameter === config.parameter);
          const latestObs = matchingObs[matchingObs.length - 1];

          const quality = qualityAssessments.find(
            (q) => latestObs && q.observation_id === latestObs.observation_id
          ) || qualityAssessments[0];

          const isAnomaly = anomaly?.is_anomaly ?? false;
          const zScore = anomaly?.z_score;
          const baselineMean = anomaly?.baseline_mean ?? 0;
          const baselineStd = anomaly?.baseline_std ?? 0;
          const currentValue = latestObs?.value ?? anomaly?.value ?? 0;
          const qualityGrade = quality?.status || 'VALID';
          const qualityScore = quality?.quality_score ?? 1.0;
          const trendDirection = feature?.trend_direction || 'STABLE';

          const trendSymbol =
            trendDirection === 'RISING' ? '↑ Rising' :
            trendDirection === 'FALLING' ? '↓ Falling' : '→ Stable';

          return (
            <div
              key={config.parameter}
              className={`card sensor-card ${isAnomaly ? 'card-anomalous' : ''}`}
              style={{ '--sensor-color': config.accentColor } as React.CSSProperties}
            >
              <div className="sensor-card-top">
                <div className="sensor-header-left">
                  <span className="sensor-icon">{config.icon}</span>
                  <div>
                    <h4 className="sensor-name">{config.displayName}</h4>
                    <span className="sensor-key font-mono">{config.parameter}</span>
                  </div>
                </div>
                <div className="sensor-badges">
                  <span className={`badge ${qualityGrade === 'VALID' ? 'badge-success' : 'badge-warning'}`}>
                    {qualityGrade}
                  </span>
                  <span className={`badge ${isAnomaly ? 'badge-danger' : 'badge-secondary'}`}>
                    {isAnomaly ? 'ANOMALOUS' : 'NORMAL'}
                  </span>
                </div>
              </div>

              {/* Main Metric Value */}
              <div className="sensor-value-block">
                <div className="sensor-value-row">
                  <span className="sensor-number">{currentValue.toFixed(2)}</span>
                  <span className="sensor-unit">{config.unit}</span>
                </div>
                <span className={`trend-indicator trend-${trendDirection.toLowerCase()}`}>
                  {trendSymbol}
                </span>
              </div>

              {/* Metric Breakdown Table */}
              <div className="sensor-stats-grid">
                <div className="sensor-stat-row">
                  <span className="stat-label">Baseline Mean (μ):</span>
                  <span className="stat-value font-mono">
                    {baselineMean.toFixed(2)} {config.unit}
                  </span>
                </div>
                <div className="sensor-stat-row">
                  <span className="stat-label">Baseline Std (σ):</span>
                  <span className="stat-value font-mono">
                    ±{baselineStd.toFixed(2)} {config.unit}
                  </span>
                </div>
                <div className="sensor-stat-row">
                  <span className="stat-label">Z-Score Deviation:</span>
                  <span className={`stat-value font-mono font-bold ${
                    typeof zScore === 'number' && Math.abs(zScore) >= 2 ? 'text-danger' :
                    typeof zScore === 'number' && Math.abs(zScore) >= 1.5 ? 'text-warning' : 'text-success'
                  }`}>
                    {typeof zScore === 'number' && !isNaN(zScore) ? `${zScore > 0 ? '+' : ''}${zScore.toFixed(2)}σ` : '0.00σ'}
                  </span>
                </div>
                <div className="sensor-stat-row">
                  <span className="stat-label">Quality Score:</span>
                  <span className="stat-value font-mono">
                    {(qualityScore * 100).toFixed(0)}% ({qualityGrade})
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Sensor Trend Curves */}
      <div className="telemetry-charts-wrapper">
        <div className="section-header">
          <div>
            <h4 className="section-title">Telemetry Time-Series &amp; Baseline Envelopes</h4>
            <p className="section-subtitle">
              Visualizing historical sequence against baseline mean (blue dashed line) and +2σ threshold (red dashed line)
            </p>
          </div>
        </div>
        <div className="charts-grid">
          {SENSOR_CONFIGS.map((config) => {
            const anomaly = anomalyAssessments.find((a) => a.parameter === config.parameter);
            return (
              <TelemetryChart
                key={config.parameter}
                parameter={config.parameter}
                title={config.displayName}
                unit={config.unit}
                color={config.accentColor}
                observations={historyObservations}
                baselineMean={anomaly?.baseline_mean}
                baselineStd={anomaly?.baseline_std}
                height={170}
              />
            );
          })}
        </div>
      </div>
    </div>
  );
};
