import type { DisasterType } from '../api/types';

export type SimpleLevel = 'safe' | 'watch' | 'warning' | 'critical';

export function normalizeLevel(raw?: string | null): SimpleLevel {
  if (!raw) return 'safe';
  const v = raw.toUpperCase();
  if (v === 'CRITICAL' || v === 'DANGER' || v === 'SEVERE') return 'critical';
  if (v === 'WARNING' || v === 'HIGH') return 'warning';
  if (v === 'WATCH' || v === 'MONITORING' || v === 'ADVISORY' || v === 'MODERATE') return 'watch';
  return 'safe';
}

export interface LevelMeta {
  level: SimpleLevel;
  label: string;
  shortLabel: string;
  tagline: string;
  emoji: string;
  color: string;
  step: number;
}

export const LEVEL_META: Record<SimpleLevel, LevelMeta> = {
  safe: {
    level: 'safe',
    label: 'All Safe',
    shortLabel: 'Safe',
    tagline: 'No danger right now',
    emoji: '🟢',
    color: '#16a34a',
    step: 1,
  },
  watch: {
    level: 'watch',
    label: 'Be Alert',
    shortLabel: 'Watch',
    tagline: 'Conditions are changing',
    emoji: '🟡',
    color: '#d97706',
    step: 2,
  },
  warning: {
    level: 'warning',
    label: 'Warning',
    shortLabel: 'Warning',
    tagline: 'Risk is rising — get ready',
    emoji: '🟠',
    color: '#ea580c',
    step: 3,
  },
  critical: {
    level: 'critical',
    label: 'Danger',
    shortLabel: 'Danger',
    tagline: 'Act right now to stay safe',
    emoji: '🔴',
    color: '#dc2626',
    step: 4,
  },
};

export interface HazardMeta {
  type: DisasterType;
  label: string;
  icon: string;
}

export const HAZARD_META: Record<DisasterType, HazardMeta> = {
  FLOOD: { type: 'FLOOD', label: 'Flood', icon: '🌊' },
  LANDSLIDE: { type: 'LANDSLIDE', label: 'Landslide', icon: '⛰️' },
  EARTHQUAKE: { type: 'EARTHQUAKE', label: 'Earthquake', icon: '⚡' },
};

export interface SimpleActionTip {
  icon: string;
  text: string;
}

export function getSimpleActions(level: SimpleLevel, hazard: DisasterType): SimpleActionTip[] {
  if (level === 'safe') {
    return [
      { icon: '✓', text: 'No action needed' },
    ];
  }
  if (level === 'watch') {
    return [
      { icon: '👀', text: 'Check updates later' },
      { icon: '📱', text: 'Keep phone charged' },
      { icon: '🎒', text: 'Keep essentials ready' },
    ];
  }
  if (hazard === 'LANDSLIDE') {
    return level === 'critical'
      ? [
          { icon: '🏃', text: 'Move away from hills now' },
          { icon: '🚧', text: 'Avoid mountain roads' },
          { icon: '📞', text: 'Call 112 if trapped' },
        ]
      : [
          { icon: '👀', text: 'Watch for ground cracks' },
          { icon: '🚧', text: 'Skip steep roads' },
          { icon: '🏠', text: 'Stay on firm ground' },
        ];
  }
  if (hazard === 'EARTHQUAKE') {
    return level === 'critical'
      ? [
          { icon: '🛡️', text: 'Drop, cover & hold on' },
          { icon: '🚶', text: 'Use stairs, stay outside' },
          { icon: '🔥', text: 'Turn off gas line' },
        ]
      : [
          { icon: '🪟', text: 'Move away from glass' },
          { icon: '🎒', text: 'Keep go-bag near door' },
          { icon: '📱', text: 'Stay alert for shakes' },
        ];
  }
  // FLOOD
  return level === 'critical'
    ? [
        { icon: '⛰️', text: 'Move to high ground now' },
        { icon: '⚡', text: 'Turn off power & gas' },
        { icon: '🚫', text: 'Never cross floodwater' },
      ]
    : [
        { icon: '📦', text: 'Move valuables upstairs' },
        { icon: '🚗', text: 'Park away from drains' },
        { icon: '📱', text: 'Alert your family' },
      ];
}

export function getTimeWindow(level: SimpleLevel): string {
  switch (level) {
    case 'critical': return 'Under 30 mins';
    case 'warning': return 'About 1 hour';
    case 'watch': return '2–3 hours';
    default: return 'All clear';
  }
}

export interface GaugeInfo {
  key: string;
  label: string;
  icon: string;
  value: number;
  unit: string;
  normal: number;
  max: number;
  warnAt: number;
  dangerAt: number;
  status: SimpleLevel;
  statusLabel: string;
  percent: number;
}

export function buildGauge(
  key: string,
  label: string,
  icon: string,
  value: number,
  unit: string,
  normal: number,
  warnAt: number,
  dangerAt: number,
  max: number
): GaugeInfo {
  const status: SimpleLevel =
    value >= dangerAt ? 'critical' : value >= warnAt ? 'warning' : value >= (normal + warnAt) * 0.65 ? 'watch' : 'safe';
  const statusLabel =
    status === 'critical' ? 'Very High' : status === 'warning' ? 'High' : status === 'watch' ? 'Rising' : 'Normal';
  const percent = Math.max(4, Math.min(100, Math.round((value / max) * 100)));
  return { key, label, icon, value, unit, normal, max, warnAt, dangerAt, status, statusLabel, percent };
}

export function getSimpleForecastText(level: SimpleLevel, hazard: DisasterType): string {
  if (level === 'safe') return 'Calm ahead';
  if (level === 'watch') return 'May rise slightly';
  if (hazard === 'EARTHQUAKE') return level === 'critical' ? 'Aftershocks likely' : 'Stay alert';
  if (hazard === 'LANDSLIDE') return level === 'critical' ? 'Slope risk high' : 'Wet slopes ahead';
  return level === 'critical' ? 'Water still rising' : 'More rain coming';
}
