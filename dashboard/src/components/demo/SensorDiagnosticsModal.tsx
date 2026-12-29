import React, { useState } from 'react';
import type { MonitoredLocation } from '../../types/dashboard';
import type { LocationItem } from '../../data/indiaLocations';
import type { DisasterType } from '../../api/types';
import {
  buildGauge,
  getSimpleActions,
  getTimeWindow,
  HAZARD_META,
  LEVEL_META,
  normalizeLevel,
} from '../../utils/simpleStatus';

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
  disasterType,
  initialTab = 'sensors',
}) => {
  const [tab, setTab] = useState<'sensors' | 'emergency'>(initialTab);
  const [prevOpen, setPrevOpen] = useState(isOpen);

  if (isOpen !== prevOpen) {
    setPrevOpen(isOpen);
    if (isOpen) setTab(initialTab);
  }

  if (!isOpen) return null;

  const level = normalizeLevel(monitoredLocation?.severity || locationItem.risk);
  const meta = LEVEL_META[level];
  const hazard = HAZARD_META[disasterType] || HAZARD_META.FLOOD;
  const actions = getSimpleActions(level, disasterType);

  const sensors = monitoredLocation?.sensors || [];
  const valOf = (key: string, fallback: number) =>
    sensors.find((s) => s.parameterKey === key)?.currentValue ?? fallback;

  const rows =
    disasterType === 'LANDSLIDE'
      ? [
          buildGauge('rainfall', 'Rain', '🌧️', valOf('rainfall', locationItem.rainfall), 'mm', 6, 22, 40, 80),
          buildGauge('ground_tilt', 'Slope Tilt', '📐', valOf('ground_tilt', 0.6), '°', 0.6, 1.8, 3.2, 6),
          buildGauge('soil_moisture', 'Wet Soil', '🌱', valOf('soil_moisture', locationItem.soilMoisture), '%', 42, 68, 82, 100),
        ]
      : disasterType === 'EARTHQUAKE'
      ? [
          buildGauge('ground_acceleration', 'Shake', '⚡', valOf('ground_acceleration', locationItem.groundAcceleration ?? 0.02), 'g', 0.02, 0.1, 0.22, 0.45),
          buildGauge('seismic_vibration', 'Vibration', '〰️', valOf('seismic_vibration', locationItem.seismicVibration ?? 0.15), 'mm/s', 0.15, 0.6, 1.2, 2.2),
        ]
      : [
          buildGauge('rainfall', 'Rain', '🌧️', valOf('rainfall', locationItem.rainfall), 'mm', 6, 25, 45, 90),
          buildGauge('water_level', 'Water Level', '💧', valOf('water_level', locationItem.waterLevel), 'm', 1.2, 2.6, 3.6, 5.5),
          buildGauge('soil_moisture', 'Wet Soil', '🌱', valOf('soil_moisture', locationItem.soilMoisture), '%', 38, 65, 80, 100),
        ];

  return (
    <div className="sui-backdrop" onClick={onClose}>
      <div className="sui-modal" onClick={(e) => e.stopPropagation()}>
        <div className="sui-modal-head">
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span style={{ fontSize: 24 }}>{meta.emoji}</span>
            <div>
              <strong style={{ fontSize: 18, display: 'block' }}>{locationItem.name}</strong>
              <span style={{ fontSize: 13, color: 'var(--sui-text-soft)' }}>
                {hazard.icon} {hazard.label} · {meta.label}
              </span>
            </div>
          </div>

          <button type="button" className="sui-icon-btn" onClick={onClose} aria-label="Close">
            ✕
          </button>
        </div>

        <div className="sui-modal-body">
          {/* Simple 2-Tab Switch */}
          <div className="sui-seg-group" style={{ width: '100%' }}>
            <button
              type="button"
              className={`sui-seg-btn ${tab === 'sensors' ? 'active' : ''}`}
              style={{ flex: 1, justifyContent: 'center' }}
              onClick={() => setTab('sensors')}
            >
              Readings
            </button>
            <button
              type="button"
              className={`sui-seg-btn ${tab === 'emergency' ? 'active' : ''}`}
              style={{ flex: 1, justifyContent: 'center' }}
              onClick={() => setTab('emergency')}
            >
              What to do
            </button>
          </div>

          {tab === 'sensors' ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              {rows.map((r) => (
                <div
                  key={r.key}
                  style={{
                    padding: '14px 16px',
                    borderRadius: 'var(--sui-radius-md)',
                    background: 'var(--sui-surface-alt)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 8,
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <span style={{ fontSize: 15, fontWeight: 600 }}>
                      {r.icon} {r.label}
                    </span>
                    <span className={`sui-pill ${r.status}`}>{r.statusLabel}</span>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between' }}>
                    <strong style={{ fontSize: 22 }}>
                      {r.value} {r.unit}
                    </strong>
                    <span style={{ fontSize: 12.5, color: 'var(--sui-text-muted)' }}>
                      Normal: {r.normal} {r.unit}
                    </span>
                  </div>

                  <div className="sui-bar-track" style={{ background: 'var(--sui-surface)' }}>
                    <div className={`sui-bar-fill ${r.status}`} style={{ width: `${r.percent}%` }} />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div
                style={{
                  padding: '14px 16px',
                  borderRadius: 'var(--sui-radius-md)',
                  background: `var(--sui-${level}-bg)`,
                  border: `1px solid var(--sui-${level}-border)`,
                  color: `var(--sui-${level}-text)`,
                  fontWeight: 700,
                  fontSize: 15,
                  display: 'flex',
                  justifyContent: 'space-between',
                }}
              >
                <span>{meta.label}</span>
                <span>⏱ {getTimeWindow(level)}</span>
              </div>

              {actions.map((tip) => (
                <div
                  key={tip.text}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 12,
                    padding: '14px 16px',
                    borderRadius: 'var(--sui-radius-md)',
                    background: 'var(--sui-surface-alt)',
                    fontSize: 15,
                    fontWeight: 600,
                  }}
                >
                  <span style={{ fontSize: 22 }}>{tip.icon}</span>
                  <span>{tip.text}</span>
                </div>
              ))}

              {level === 'critical' && (
                <div
                  style={{
                    padding: '12px 16px',
                    borderRadius: 'var(--sui-radius-md)',
                    border: '1px solid var(--sui-critical-border)',
                    fontSize: 14,
                    fontWeight: 700,
                    color: 'var(--sui-critical-text)',
                    textAlign: 'center',
                  }}
                >
                  📞 Emergency Helpline: 112
                </div>
              )}
            </div>
          )}

          <button type="button" className="sui-btn sui-btn-primary" style={{ width: '100%' }} onClick={onClose}>
            Done
          </button>
        </div>
      </div>
    </div>
  );
};
