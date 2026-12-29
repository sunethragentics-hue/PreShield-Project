import type { PipelineResult, DisasterType } from '../api/types';

export type SeverityLevel = 'NORMAL' | 'WARNING' | 'CRITICAL' | 'MONITORING';

export type TrendType = 'RISING' | 'FALLING' | 'STABLE' | 'INSUFFICIENT_DATA';

export type TabId = 'overview' | 'map' | 'disasters' | 'sensors' | 'history';

export interface SensorCondition {
  id: string;
  name: string;
  parameterKey: string;
  currentValue: number;
  unit: string;
  trend: TrendType;
  trendLabel: string;
  isAnomaly: boolean;
  history: number[];
  status: SeverityLevel;
  baselineMean?: number;
  zScore?: number;
}

export interface MonitoredLocation {
  id: string;
  siteId: string;
  name: string;
  shortName: string;
  region: string;
  latitude: number;
  longitude: number;
  disasterType: DisasterType;
  severity: SeverityLevel;
  status: string;
  lastUpdated: string;
  sensors: SensorCondition[];
  affectedSensors: string[];
  trend: 'Rising' | 'Falling' | 'Stable';
  anomalyDetected: boolean;
  anomalyCount: number;
  evidenceCoverage: number;
  explanation: string;
  whyExplanation: string;
  rawResult?: PipelineResult | null;
}

export interface ActiveEvent {
  id: string;
  locationId: string;
  locationName: string;
  disasterType: DisasterType;
  severity: SeverityLevel;
  status: string;
  affectedSensors: {
    name: string;
    trend: TrendType;
    value?: string;
  }[];
  updatedAt: string;
  summary: string;
}

export interface HistoryEvent {
  id: string;
  time: string;
  timestamp: string;
  location: string;
  locationId: string;
  event: string;
  disasterType: DisasterType;
  status: string;
  severity: SeverityLevel;
  trend: 'Rising' | 'Falling' | 'Stable';
  description: string;
}

export interface DisasterCategorySummary {
  type: DisasterType;
  name: string;
  icon: string;
  activeLocations: number;
  criticalCount: number;
  warningCount: number;
  normalCount: number;
  isSupported: boolean;
  statusMessage: string;
  description: string;
}

export interface SummaryStats {
  monitoredLocations: number;
  activeEvents: number;
  normalLocations: number;
  warningLocations: number;
  criticalLocations: number;
}

export interface MapMarkerLocation {
  id: string;
  name: string;
  shortName: string;
  latitude: number;
  longitude: number;
  disasterType: DisasterType;
  severity: SeverityLevel;
  status: string;
  lastUpdated: string;
  affectedSensors?: string[];
  trend?: string;
  anomaly?: string;
  explanation?: string;
}
