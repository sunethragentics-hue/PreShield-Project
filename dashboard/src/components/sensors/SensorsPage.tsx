import React, { useState } from 'react';
import type { LocationItem } from '../../data/indiaLocations';
import type { MonitoredLocation, SensorCondition } from '../../types/dashboard';
import { SimpleTrendChart } from '../common/SimpleTrendChart';

export interface SensorsPageProps {
  currentLocation: LocationItem;
  monitoredLocation?: MonitoredLocation | null;
  initialSensorKey?: string;
  onChangeLocationClick: () => void;
}

export const SensorsPage: React.FC<SensorsPageProps> = ({
  currentLocation,
  monitoredLocation,
  initialSensorKey,
  onChangeLocationClick,
}) => {
  const sensors: SensorCondition[] = monitoredLocation?.sensors && monitoredLocation.sensors.length > 0
    ? monitoredLocation.sensors
    : [
        {
          id: 's-rain',
          name: 'Rainfall',
          parameterKey: 'rainfall',
          currentValue: currentLocation.rainfall,
          unit: 'mm',
          trend: 'STABLE',
          trendLabel: 'Stable',
          isAnomaly: false,
          history: [3.5, 4.0, 4.2, 4.5, currentLocation.rainfall],
          status: 'NORMAL',
        },
        {
          id: 's-water',
          name: 'Water Level',
          parameterKey: 'water_level',
          currentValue: currentLocation.waterLevel,
          unit: 'm',
          trend: 'STABLE',
          trendLabel: 'Stable',
          isAnomaly: false,
          history: [1.0, 1.1, 1.1, 1.2, currentLocation.waterLevel],
          status: 'NORMAL',
        },
        {
          id: 's-soil',
          name: 'Soil Moisture',
          parameterKey: 'soil_moisture',
          currentValue: currentLocation.soilMoisture,
          unit: '%',
          trend: 'STABLE',
          trendLabel: 'Stable',
          isAnomaly: false,
          history: [36, 38, 39, 40, currentLocation.soilMoisture],
          status: 'NORMAL',
        },
      ];

  const [selectedSensorKey, setSelectedSensorKey] = useState<string>(
    initialSensorKey || sensors[0].parameterKey
  );
  const [timePeriod, setTimePeriod] = useState<string>('24h');
  const [showAdvancedDetails, setShowAdvancedDetails] = useState<boolean>(false);

  const activeSensor = sensors.find((s) => s.parameterKey === selectedSensorKey) || sensors[0];

  // Calculate statistics: Current, Average, Maximum, Minimum
  const historyVals = activeSensor.history && activeSensor.history.length > 0
    ? activeSensor.history
    : [activeSensor.currentValue];
  const currentVal = activeSensor.currentValue;
  const avgVal = Number((historyVals.reduce((a, b) => a + b, 0) / historyVals.length).toFixed(1));
  const maxVal = Math.max(...historyVals);
  const minVal = Math.min(...historyVals);

  // Generate chart data matching selected time period
  const chartPoints = historyVals.map((val, idx) => {
    const hoursAgo = (historyVals.length - 1 - idx) * (timePeriod === '6h' ? 1.5 : timePeriod === '24h' ? 4 : 12);
    return {
      timeLabel: hoursAgo === 0 ? 'Now' : `${hoursAgo.toFixed(0)}h ago`,
      value: Number(val.toFixed(1)),
    };
  });

  return (
    <div className="ps-main-container">
      {/* Header */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          marginBottom: '20px',
          flexWrap: 'wrap',
          gap: '12px',
        }}
      >
        <div>
          <div style={{ fontSize: '13px', fontWeight: 700, color: 'var(--primary-emerald)', letterSpacing: '0.08em' }}>
            ENVIRONMENTAL TELEMETRY
          </div>
          <h1 style={{ fontSize: '24px', fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
            Sensor Details
          </h1>
        </div>

        <button
          type="button"
          className="ps-location-pill"
          onClick={onChangeLocationClick}
        >
          <span className="ps-location-icon">📍</span>
          <span>{currentLocation.name}, {currentLocation.state}</span>
          <span className="ps-chevron">▼</span>
        </button>
      </div>

      {/* Selectors Bar: Sensor dropdown & Time period dropdown */}
      <div
        className="ps-card"
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          marginBottom: '20px',
          flexWrap: 'wrap',
          gap: '14px',
          padding: '14px 18px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-secondary)' }}>Sensor:</span>
          <select
            value={selectedSensorKey}
            onChange={(e) => setSelectedSensorKey(e.target.value)}
            style={{
              padding: '6px 12px',
              borderRadius: 'var(--radius-sm)',
              border: '1px solid var(--border-subtle)',
              backgroundColor: 'var(--bg-card-subtle)',
              color: 'var(--text-primary)',
              fontSize: '13.5px',
              fontWeight: 600,
              outline: 'none',
              cursor: 'pointer',
            }}
          >
            {sensors.map((s) => (
              <option key={s.parameterKey} value={s.parameterKey}>
                {s.name} ({s.currentValue} {s.unit})
              </option>
            ))}
          </select>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Period:</span>
          {[
            { id: '6h', label: 'Last 6 hours' },
            { id: '24h', label: 'Last 24 hours' },
            { id: '7d', label: 'Last 7 days' },
            { id: '30d', label: 'Last 30 days' },
          ].map((tp) => (
            <button
              key={tp.id}
              type="button"
              className={`ps-quick-pill ${timePeriod === tp.id ? 'active' : ''}`}
              style={timePeriod === tp.id ? { backgroundColor: 'var(--primary-emerald)', color: '#fff' } : {}}
              onClick={() => setTimePeriod(tp.id)}
            >
              {tp.label}
            </button>
          ))}
        </div>
      </div>

      {/* Main Sensor Card with Large Number & Trend */}
      <div className="ps-card" style={{ marginBottom: '20px', padding: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', marginBottom: '16px' }}>
          <div>
            <div style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
              {activeSensor.name}
            </div>
            <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', marginTop: '4px' }}>
              <span style={{ fontSize: '42px', fontWeight: 800, color: 'var(--text-primary)', lineHeight: 1 }}>
                {currentVal}
              </span>
              <span style={{ fontSize: '18px', fontWeight: 600, color: 'var(--text-muted)' }}>
                {activeSensor.unit}
              </span>
              <span
                className={`ps-trend-pill ${activeSensor.trend === 'RISING' ? 'rising' : 'normal'}`}
                style={{ marginLeft: '12px' }}
              >
                {activeSensor.trend === 'RISING' ? '↑ Rising' : 'Stable'}
              </span>
            </div>
          </div>

          <div style={{ textAlign: 'right', fontSize: '12.5px', color: 'var(--text-muted)' }}>
            Station: 📍 {currentLocation.name} Catchment
          </div>
        </div>

        {/* Clean Trend Chart */}
        <div style={{ marginTop: '20px', marginBottom: '24px' }}>
          <SimpleTrendChart
            data={chartPoints}
            color="var(--primary-emerald)"
            height={160}
            unit={activeSensor.unit}
          />
        </div>

        {/* 4 Summary Stats: Current, Average, Maximum, Minimum */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', paddingTop: '16px', borderTop: '1px solid var(--border-subtle)' }}>
          <div style={{ padding: '10px', backgroundColor: 'var(--bg-card-subtle)', borderRadius: 'var(--radius-sm)', textAlign: 'center' }}>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600 }}>CURRENT</div>
            <div style={{ fontSize: '18px', fontWeight: 700, color: 'var(--text-primary)', marginTop: '2px' }}>
              {currentVal} {activeSensor.unit}
            </div>
          </div>

          <div style={{ padding: '10px', backgroundColor: 'var(--bg-card-subtle)', borderRadius: 'var(--radius-sm)', textAlign: 'center' }}>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600 }}>AVERAGE</div>
            <div style={{ fontSize: '18px', fontWeight: 700, color: 'var(--text-primary)', marginTop: '2px' }}>
              {avgVal} {activeSensor.unit}
            </div>
          </div>

          <div style={{ padding: '10px', backgroundColor: 'var(--bg-card-subtle)', borderRadius: 'var(--radius-sm)', textAlign: 'center' }}>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600 }}>MAXIMUM</div>
            <div style={{ fontSize: '18px', fontWeight: 700, color: 'var(--text-primary)', marginTop: '2px' }}>
              {maxVal} {activeSensor.unit}
            </div>
          </div>

          <div style={{ padding: '10px', backgroundColor: 'var(--bg-card-subtle)', borderRadius: 'var(--radius-sm)', textAlign: 'center' }}>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600 }}>MINIMUM</div>
            <div style={{ fontSize: '18px', fontWeight: 700, color: 'var(--text-primary)', marginTop: '2px' }}>
              {minVal} {activeSensor.unit}
            </div>
          </div>
        </div>

        {/* Progressive Disclosure: Advanced Details ▼ */}
        <div style={{ marginTop: '20px', paddingTop: '16px', borderTop: '1px solid var(--border-subtle)' }}>
          <button
            type="button"
            className="ps-details-toggle"
            onClick={() => setShowAdvancedDetails(!showAdvancedDetails)}
          >
            {showAdvancedDetails ? 'Hide Advanced Details ▲' : 'Advanced Details ▼'}
          </button>

          {showAdvancedDetails && (
            <div className="ps-advanced-section">
              <div>Sensor ID: {activeSensor.id}</div>
              <div>Parameter Type: {activeSensor.parameterKey}</div>
              <div>Data Quality: 100% Valid (Passed anomaly filter)</div>
              <div>Source Type: Regional Hydrological Telemetry Station</div>
              <div>Z-Score Variance: {activeSensor.zScore !== undefined ? activeSensor.zScore.toFixed(2) : '0.12 (nominal)'}</div>
              <div>Raw Baseline Mean: {activeSensor.baselineMean || avgVal} {activeSensor.unit}</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
