import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import {
  fetchLatestPipelineResult,
  fetchObservations,
  fetchScenarios,
  runScenario,
  fetchDisasterObservations,
  evaluateDisasterPipeline,
  ingestObservationBatch,
} from '../api';
import type {
  PipelineResult,
  Observation,
  ScenarioInfo,
  ReplayResult,
  DisasterType,
} from '../api/types';
import type {
  MonitoredLocation,
  HistoryEvent,
  SeverityLevel,
} from '../types/dashboard';
import { adaptLocationsData } from '../utils/dataAdapter';
import { formatTimeOfDay } from '../utils/formatters';
import { buildPipelineResultForLocation, getSiteIdForLocationId } from '../utils/pipelineGenerator';
import { PRIMARY_MONITORED_LOCATIONS } from '../data/indiaLocations';

export interface CustomScenarioParams {
  disasterType: DisasterType;
  locationId: string;
  severityPreset?: 'BASELINE' | 'ADVISORY' | 'WARNING' | 'CRITICAL';
  rainfall?: number;
  waterLevel?: number;
  soilMoisture?: number;
  groundTilt?: number;
  groundAcceleration?: number;
  label?: string;
}

export interface UseDisasterDataReturn {
  connected: boolean;
  loading: boolean;
  actionLoading: boolean;
  error: string | null;
  lastUpdated: Date | null;
  autoRefresh: boolean;
  setAutoRefresh: (val: boolean) => void;
  refreshData: () => Promise<void>;

  // Filter & Selection State
  filterDisaster: string; // 'ALL' | 'FLOOD' | 'LANDSLIDE' | 'EARTHQUAKE'
  setFilterDisaster: (d: string) => void;
  filterSeverity: string; // 'ALL' | 'NORMAL' | 'WARNING' | 'CRITICAL'
  setFilterSeverity: (s: string) => void;
  selectedLocationId: string | null;
  setSelectedLocationId: (id: string | null) => void;
  selectedLocation: MonitoredLocation | null;

  // Modals & Drawers
  isLocationModalOpen: boolean;
  setIsLocationModalOpen: (open: boolean) => void;
  isTechDrawerOpen: boolean;
  setIsTechDrawerOpen: (open: boolean) => void;
  openLocationDetails: (locationId: string) => void;

  // Adapted presentation data
  locations: MonitoredLocation[];
  filteredLocations: MonitoredLocation[];
  activeEvents: ReturnType<typeof adaptLocationsData>['activeEvents'];
  summaryStats: ReturnType<typeof adaptLocationsData>['summaryStats'];
  disasterSummaries: ReturnType<typeof adaptLocationsData>['disasterSummaries'];
  historyEvents: ReturnType<typeof adaptLocationsData>['historyEvents'];

  // Raw backend records (for Technical View & audit)
  rawPipelineResult: PipelineResult | null;
  rawObservations: Observation[];
  scenarios: ScenarioInfo[];
  replayResult: ReplayResult | null;

  // Live Simulation Player
  simDisasterType: DisasterType;
  setSimDisasterType: (type: DisasterType) => void;
  simLocationId: string;
  setSimLocationId: (id: string) => void;
  simStep: number;
  simMaxSteps: number;
  simIsPlaying: boolean;
  simSpeed: number;
  setSimSpeed: (speed: number) => void;
  playSimulation: () => void;
  pauseSimulation: () => void;
  stepForwardSimulation: () => Promise<void>;
  stepBackwardSimulation: () => Promise<void>;
  resetSimulation: () => Promise<void>;
  resetAllStationsToBaseline: () => void;
  jumpToSimulationStep: (step: number) => Promise<void>;
  applyCustomScenario: (params: CustomScenarioParams) => Promise<void>;

  // Actions
  triggerDisasterDemo: (type: DisasterType, stepCount?: number) => Promise<void>;
  triggerScenario: (scenarioType: string) => Promise<void>;
}

export function useDisasterData(): UseDisasterDataReturn {
  const [connected, setConnected] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(false);
  const [actionLoading, setActionLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [autoRefresh, setAutoRefresh] = useState<boolean>(true);

  // Filters & selection
  const [filterDisaster, setFilterDisaster] = useState<string>('ALL');
  const [filterSeverity, setFilterSeverity] = useState<string>('ALL');
  const [selectedLocationId, setSelectedLocationId] = useState<string | null>('loc-bangalore');

  // Modals
  const [isLocationModalOpen, setIsLocationModalOpen] = useState<boolean>(false);
  const [isTechDrawerOpen, setIsTechDrawerOpen] = useState<boolean>(false);

  // Backend state
  const [rawPipelineResult, setRawPipelineResult] = useState<PipelineResult | null>(null);
  const [rawObservations, setRawObservations] = useState<Observation[]>([]);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [replayResult, setReplayResult] = useState<ReplayResult | null>(null);
  const [currentDisasterType, setCurrentDisasterType] = useState<DisasterType>('FLOOD');

  // Multi-station simulation overrides (stationId -> overridden values)
  const [stationOverrides, setStationOverrides] = useState<Record<string, Partial<MonitoredLocation>>>({});

  // Dynamic live history logs generated during simulations
  const [dynamicHistory, setDynamicHistory] = useState<HistoryEvent[]>(() => [
    {
      id: 'h-init-1',
      time: formatTimeOfDay(new Date(Date.now() - 5 * 60 * 1000)),
      timestamp: new Date(Date.now() - 5 * 60 * 1000).toISOString(),
      location: 'Regional Mesh',
      locationId: 'loc-bangalore',
      event: 'System Calibration',
      disasterType: 'FLOOD',
      status: 'Normal',
      severity: 'NORMAL',
      trend: 'Stable',
      description: 'All 12 regional telemetry stations connected. Initial baseline normal variance established.',
    },
  ]);

  // Live Simulation Player state
  const [simDisasterType, setSimDisasterType] = useState<DisasterType>('FLOOD');
  const [simLocationId, setSimLocationId] = useState<string>('loc-bangalore');
  const [simStep, setSimStep] = useState<number>(1);
  const [simIsPlaying, setSimIsPlaying] = useState<boolean>(false);
  const [simSpeed, setSimSpeed] = useState<number>(1);
  const simMaxSteps = 4;
  const isPlayingRef = useRef<boolean>(simIsPlaying);
  useEffect(() => {
    isPlayingRef.current = simIsPlaying;
  }, [simIsPlaying]);

  // Data loader from real FastAPI backend
  const refreshData = useCallback(async (isManual: boolean = false) => {
    if (isManual) setLoading(true);
    try {
      const [pipeRes, obsRes, scRes] = await Promise.all([
        fetchLatestPipelineResult().catch(() => null),
        fetchObservations('site-01', 50).catch(() => null),
        fetchScenarios().catch(() => null),
      ]);

      const anySuccess = Boolean(pipeRes) || obsRes !== null || scRes !== null;
      setConnected(anySuccess);

      if (pipeRes) {
        setRawPipelineResult(pipeRes);
        if (pipeRes.disaster_type) {
          setCurrentDisasterType(pipeRes.disaster_type);
        }
      }
      if (obsRes) setRawObservations(obsRes);
      if (scRes && scRes.length > 0) setScenarios(scRes);

      setError(null);
      if (anySuccess) setLastUpdated(new Date());
    } catch (err: unknown) {
      setConnected(false);
      const msg = err instanceof Error ? err.message : 'Backend connection error';
      setError(msg);
    } finally {
      if (isManual) setLoading(false);
    }
  }, []);

  // Initial load
  useEffect(() => {
    refreshData(true);
  }, [refreshData]);

  // Auto-refresh interval (5s) when simulation is NOT actively playing
  useEffect(() => {
    if (!autoRefresh || simIsPlaying) return;
    const interval = window.setInterval(() => {
      refreshData(false);
    }, 5000);
    return () => window.clearInterval(interval);
  }, [autoRefresh, simIsPlaying, refreshData]);

  // Helper to map station ID to real display city name
  const getStationShortName = useCallback((locId: string) => {
    const known = PRIMARY_MONITORED_LOCATIONS.find((l) => l.id === locId);
    if (known) return known.name;
    const map: Record<string, string> = {
      'loc-bangalore': 'Bengaluru',
      'loc-mysore': 'Mysuru',
      'loc-wayanad': 'Wayanad',
      'loc-mangalore': 'Mangaluru',
      'loc-tumkur': 'Tumakuru',
      'loc-coorg': 'Kodagu',
      'loc-shimoga': 'Shivamogga',
      'loc-hassan': 'Hassan',
      'loc-ooty': 'Ooty',
      'loc-belgaum': 'Belagavi',
      'loc-udupi': 'Udupi',
      'loc-chikmagalur': 'Chikkamagaluru',
    };
    return map[locId] || 'City';
  }, []);

  // Keep a ref to latest connected status so simulation never stalls when backend is offline
  const connectedRef = useRef<boolean>(connected);
  useEffect(() => {
    connectedRef.current = connected;
  }, [connected]);

  // Execute a specific simulation step INSTANTLY in UI (and sync backend non-blockingly if online)
  const executeSimulationStep = useCallback(
    async (step: number, disaster: DisasterType = simDisasterType, locId: string = simLocationId) => {
      setError(null);
      const siteId = getSiteIdForLocationId(locId);
      const knownCity = PRIMARY_MONITORED_LOCATIONS.find((l) => l.id === locId);
      const locName = knownCity?.name || getStationShortName(locId);

      setCurrentDisasterType(disaster);
      setSimDisasterType(disaster);
      setSimStep(step);
      setSelectedLocationId(locId);
      setSimLocationId(locId);

      // Build deterministic, realistic step telemetry immediately (0ms lag!)
      let targetSeverity: SeverityLevel = 'NORMAL';
      let statusLabel = 'NORMAL';
      let trend: 'Rising' | 'Stable' = 'Stable';
      let explanation = '';
      let sensorTelemetry: MonitoredLocation['sensors'] = [];
      let affectedSensors: string[] = [];

      if (step === 1) {
        targetSeverity = 'NORMAL';
        statusLabel = 'NORMAL';
        trend = 'Stable';
        explanation = 'All readings are normal right now.';
        if (disaster === 'FLOOD') {
          sensorTelemetry = [
            { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 6.0, unit: 'mm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [5.2, 5.5, 5.8, 6.0], status: 'NORMAL' },
            { id: `s-${locId}-water`, name: 'Water Level', parameterKey: 'water_level', currentValue: 1.2, unit: 'm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [1.1, 1.1, 1.2, 1.2], status: 'NORMAL' },
            { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 38, unit: '%', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [35, 36, 37, 38], status: 'NORMAL' },
          ];
        } else if (disaster === 'LANDSLIDE') {
          sensorTelemetry = [
            { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 5.0, unit: 'mm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [4.5, 4.7, 4.9, 5.0], status: 'NORMAL' },
            { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 40, unit: '%', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [38, 39, 40, 40], status: 'NORMAL' },
            { id: `s-${locId}-tilt`, name: 'Ground Tilt', parameterKey: 'ground_tilt', currentValue: 0.6, unit: 'deg', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [0.5, 0.5, 0.6, 0.6], status: 'NORMAL' },
          ];
        } else {
          sensorTelemetry = [
            { id: `s-${locId}-accel`, name: 'Ground Acceleration', parameterKey: 'ground_acceleration', currentValue: 0.02, unit: 'g', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [0.01, 0.02, 0.02, 0.02], status: 'NORMAL' },
            { id: `s-${locId}-vib`, name: 'Seismic Vibration', parameterKey: 'seismic_vibration', currentValue: 0.14, unit: 'mm/s', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [0.1, 0.12, 0.13, 0.14], status: 'NORMAL' },
          ];
        }
      } else if (step === 2) {
        targetSeverity = 'MONITORING';
        statusLabel = 'ADVISORY';
        trend = 'Rising';
        explanation = 'Conditions are starting to rise. Stay alert.';
        affectedSensors = disaster === 'FLOOD' ? ['Rainfall'] : disaster === 'LANDSLIDE' ? ['Soil Moisture'] : ['Ground Acceleration'];
        if (disaster === 'FLOOD') {
          sensorTelemetry = [
            { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 19.5, unit: 'mm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [6.0, 10.5, 15.0, 19.5], status: 'MONITORING' },
            { id: `s-${locId}-water`, name: 'Water Level', parameterKey: 'water_level', currentValue: 2.1, unit: 'm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [1.2, 1.5, 1.8, 2.1], status: 'MONITORING' },
            { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 55, unit: '%', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [38, 44, 50, 55], status: 'MONITORING' },
          ];
        } else if (disaster === 'LANDSLIDE') {
          sensorTelemetry = [
            { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 18.0, unit: 'mm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [5.0, 9.5, 14.0, 18.0], status: 'MONITORING' },
            { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 58, unit: '%', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [40, 46, 52, 58], status: 'MONITORING' },
            { id: `s-${locId}-tilt`, name: 'Ground Tilt', parameterKey: 'ground_tilt', currentValue: 1.3, unit: 'deg', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [0.6, 0.8, 1.0, 1.3], status: 'MONITORING' },
          ];
        } else {
          sensorTelemetry = [
            { id: `s-${locId}-accel`, name: 'Ground Acceleration', parameterKey: 'ground_acceleration', currentValue: 0.06, unit: 'g', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [0.02, 0.03, 0.05, 0.06], status: 'MONITORING' },
            { id: `s-${locId}-vib`, name: 'Seismic Vibration', parameterKey: 'seismic_vibration', currentValue: 0.38, unit: 'mm/s', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [0.14, 0.22, 0.3, 0.38], status: 'MONITORING' },
          ];
        }
      } else if (step === 3) {
        targetSeverity = 'WARNING';
        statusLabel = 'WARNING';
        trend = 'Rising';
        explanation = 'Risk is rising fast. Early alert sent with ~45 min head start.';
        affectedSensors = disaster === 'FLOOD' ? ['Rainfall', 'Water Level'] : disaster === 'LANDSLIDE' ? ['Rainfall', 'Soil Moisture', 'Ground Tilt'] : ['Ground Acceleration', 'Seismic Vibration'];
        if (disaster === 'FLOOD') {
          sensorTelemetry = [
            { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 38.0, unit: 'mm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [6.0, 19.5, 29.0, 38.0], status: 'WARNING' },
            { id: `s-${locId}-water`, name: 'Water Level', parameterKey: 'water_level', currentValue: 3.1, unit: 'm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [1.2, 2.1, 2.6, 3.1], status: 'WARNING' },
            { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 73, unit: '%', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [38, 55, 64, 73], status: 'WARNING' },
          ];
        } else if (disaster === 'LANDSLIDE') {
          sensorTelemetry = [
            { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 32.0, unit: 'mm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [5.0, 18.0, 25.0, 32.0], status: 'WARNING' },
            { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 75, unit: '%', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [40, 58, 67, 75], status: 'WARNING' },
            { id: `s-${locId}-tilt`, name: 'Ground Tilt', parameterKey: 'ground_tilt', currentValue: 2.5, unit: 'deg', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [0.6, 1.3, 1.9, 2.5], status: 'WARNING' },
          ];
        } else {
          sensorTelemetry = [
            { id: `s-${locId}-accel`, name: 'Ground Acceleration', parameterKey: 'ground_acceleration', currentValue: 0.14, unit: 'g', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [0.02, 0.06, 0.1, 0.14], status: 'WARNING' },
            { id: `s-${locId}-vib`, name: 'Seismic Vibration', parameterKey: 'seismic_vibration', currentValue: 0.85, unit: 'mm/s', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [0.14, 0.38, 0.62, 0.85], status: 'WARNING' },
          ];
        }
      } else {
        targetSeverity = 'CRITICAL';
        statusLabel = 'CRITICAL';
        trend = 'Rising';
        explanation = 'Danger level reached. People were already warned early.';
        affectedSensors = disaster === 'FLOOD' ? ['Rainfall', 'Water Level', 'Soil Moisture'] : disaster === 'LANDSLIDE' ? ['Soil Moisture', 'Ground Tilt', 'Rainfall'] : ['Ground Acceleration', 'Seismic Vibration'];
        if (disaster === 'FLOOD') {
          sensorTelemetry = [
            { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 64.0, unit: 'mm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [6.0, 19.5, 38.0, 64.0], status: 'CRITICAL' },
            { id: `s-${locId}-water`, name: 'Water Level', parameterKey: 'water_level', currentValue: 4.3, unit: 'm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [1.2, 2.1, 3.1, 4.3], status: 'CRITICAL' },
            { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 88, unit: '%', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [38, 55, 73, 88], status: 'CRITICAL' },
          ];
        } else if (disaster === 'LANDSLIDE') {
          sensorTelemetry = [
            { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 52.0, unit: 'mm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [5.0, 18.0, 32.0, 52.0], status: 'CRITICAL' },
            { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 90, unit: '%', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [40, 58, 75, 90], status: 'CRITICAL' },
            { id: `s-${locId}-tilt`, name: 'Ground Tilt', parameterKey: 'ground_tilt', currentValue: 4.2, unit: 'deg', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [0.6, 1.3, 2.5, 4.2], status: 'CRITICAL' },
          ];
        } else {
          sensorTelemetry = [
            { id: `s-${locId}-accel`, name: 'Ground Acceleration', parameterKey: 'ground_acceleration', currentValue: 0.32, unit: 'g', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [0.02, 0.06, 0.14, 0.32], status: 'CRITICAL' },
            { id: `s-${locId}-vib`, name: 'Seismic Vibration', parameterKey: 'seismic_vibration', currentValue: 1.65, unit: 'mm/s', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [0.14, 0.38, 0.85, 1.65], status: 'CRITICAL' },
          ];
        }
      }

      const pipeRes = buildPipelineResultForLocation({
        id: locId,
        siteId,
        name: locName,
        shortName: locName,
        region: knownCity?.state || 'India',
        latitude: knownCity?.latitude ?? 12.97,
        longitude: knownCity?.longitude ?? 77.59,
        disasterType: disaster,
        severity: targetSeverity,
        status: statusLabel,
        lastUpdated: new Date().toISOString(),
        sensors: sensorTelemetry,
        affectedSensors,
        trend,
        anomalyDetected: targetSeverity === 'CRITICAL' || targetSeverity === 'WARNING',
        anomalyCount: affectedSensors.length,
        evidenceCoverage: 100,
        explanation,
        whyExplanation: explanation,
      });

      const stationOverride: Partial<MonitoredLocation> = {
        id: locId,
        siteId,
        name: locName,
        shortName: locName,
        region: knownCity?.state || 'India',
        latitude: knownCity?.latitude ?? 12.97,
        longitude: knownCity?.longitude ?? 77.59,
        disasterType: disaster,
        severity: targetSeverity,
        status: statusLabel,
        trend,
        sensors: sensorTelemetry,
        affectedSensors,
        anomalyDetected: targetSeverity === 'CRITICAL' || targetSeverity === 'WARNING',
        anomalyCount: affectedSensors.length,
        explanation,
        whyExplanation: explanation,
        lastUpdated: new Date().toISOString(),
        rawResult: pipeRes,
      };

      setStationOverrides((prev) => ({
        ...prev,
        [locId]: stationOverride,
      }));
      setRawPipelineResult(pipeRes);

      const newLog: HistoryEvent = {
        id: `sim-log-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        time: formatTimeOfDay(new Date()),
        timestamp: new Date().toISOString(),
        location: locName,
        locationId: locId,
        event: disaster === 'FLOOD' ? 'Flood' : disaster === 'EARTHQUAKE' ? 'Quake' : 'Landslide',
        disasterType: disaster,
        status: step === 1 ? 'Safe' : step === 2 ? 'Watch' : step === 3 ? 'Warning' : 'Danger',
        severity: targetSeverity,
        trend,
        description: explanation,
      };
      setDynamicHistory((prev) => [newLog, ...prev.slice(0, 49)]);
      setLastUpdated(new Date());

      // Non-blocking backend sync only when FastAPI is actually connected
      if (connectedRef.current) {
        fetchDisasterObservations(disaster, siteId, step)
          .then((obs) => {
            if (obs.length > 0) {
              return Promise.all([
                evaluateDisasterPipeline(disaster, siteId, obs).catch(() => null),
                ingestObservationBatch(obs).catch(() => null),
              ]);
            }
            return null;
          })
          .catch(() => null);
      }
    },
    [simDisasterType, simLocationId, getStationShortName]
  );

  // Apply Custom Scenario with user-defined parameters or presets
  const applyCustomScenario = useCallback(
    async (params: CustomScenarioParams) => {
      setActionLoading(true);
      setError(null);
      try {
        const { disasterType, locationId, severityPreset, rainfall, waterLevel, soilMoisture, groundTilt, groundAcceleration } = params;

        let targetSeverity: SeverityLevel = 'NORMAL';
        let statusLabel = 'NORMAL';
        let explanation = '';
        let rainVal = rainfall ?? (disasterType === 'FLOOD' ? 6.2 : 5.0);
        let waterVal = waterLevel ?? 1.2;
        let soilVal = soilMoisture ?? 38.0;
        let tiltVal = groundTilt ?? 0.6;
        let accelVal = groundAcceleration ?? 0.02;

        if (severityPreset === 'CRITICAL') {
          targetSeverity = 'CRITICAL';
          statusLabel = 'CRITICAL';
          rainVal = rainfall ?? 58.0;
          waterVal = waterLevel ?? 4.2;
          soilVal = soilMoisture ?? 86.0;
          tiltVal = groundTilt ?? 4.2;
          accelVal = groundAcceleration ?? 0.32;
          explanation = 'Critical pre-disaster state triggered by user scenario. Immediate action window active (~45 min).';
        } else if (severityPreset === 'WARNING') {
          targetSeverity = 'WARNING';
          statusLabel = 'WARNING';
          rainVal = rainfall ?? 36.0;
          waterVal = waterLevel ?? 3.1;
          soilVal = soilMoisture ?? 72.0;
          tiltVal = groundTilt ?? 2.4;
          accelVal = groundAcceleration ?? 0.14;
          explanation = 'Hazard warning threshold breached. Early intervention window (~90 min).';
        } else if (severityPreset === 'ADVISORY') {
          targetSeverity = 'MONITORING';
          statusLabel = 'ADVISORY';
          rainVal = rainfall ?? 18.0;
          waterVal = waterLevel ?? 2.1;
          soilVal = soilMoisture ?? 54.0;
          tiltVal = groundTilt ?? 1.2;
          accelVal = groundAcceleration ?? 0.06;
          explanation = 'Early advisory criteria met. Monitored sensor trends elevated above variance.';
        } else if (severityPreset === 'BASELINE') {
          targetSeverity = 'NORMAL';
          statusLabel = 'NORMAL';
          rainVal = rainfall ?? 6.0;
          waterVal = waterLevel ?? 1.2;
          soilVal = soilMoisture ?? 36.0;
          tiltVal = groundTilt ?? 0.6;
          accelVal = groundAcceleration ?? 0.02;
          explanation = 'Station telemetry returned to baseline nominal parameters.';
        } else {
          // Evaluate severity strictly using parameters that belong to the active hazard
          let isCritical = false;
          let isWarning = false;
          let isAdvisory = false;

          if (disasterType === 'FLOOD') {
            isCritical = rainVal >= 45 || waterVal >= 3.6 || soilVal >= 80;
            isWarning = rainVal >= 25 || waterVal >= 2.6 || soilVal >= 65;
            isAdvisory = rainVal >= 14 || waterVal >= 1.9 || soilVal >= 50;
          } else if (disasterType === 'LANDSLIDE') {
            isCritical = rainVal >= 40 || soilVal >= 82 || tiltVal >= 3.2;
            isWarning = rainVal >= 22 || soilVal >= 68 || tiltVal >= 1.8;
            isAdvisory = rainVal >= 13 || soilVal >= 52 || tiltVal >= 1.0;
          } else {
            // EARTHQUAKE
            isCritical = accelVal >= 0.22;
            isWarning = accelVal >= 0.10;
            isAdvisory = accelVal >= 0.04;
          }

          if (isCritical) {
            targetSeverity = 'CRITICAL';
            statusLabel = 'CRITICAL';
            explanation = 'Danger level reached. Act right now to stay safe.';
          } else if (isWarning) {
            targetSeverity = 'WARNING';
            statusLabel = 'WARNING';
            explanation = 'Risk is rising fast. Get ready now.';
          } else if (isAdvisory) {
            targetSeverity = 'MONITORING';
            statusLabel = 'ADVISORY';
            explanation = 'Conditions are rising. Stay alert.';
          } else {
            targetSeverity = 'NORMAL';
            statusLabel = 'NORMAL';
            explanation = 'All readings are normal right now.';
          }
        }

        const isSevere = targetSeverity === 'CRITICAL' || targetSeverity === 'WARNING';
        const trend: 'Rising' | 'Stable' = isSevere ? 'Rising' : 'Stable';
        const sensorTrend: 'RISING' | 'STABLE' = isSevere ? 'RISING' : 'STABLE';

        let sensors: MonitoredLocation['sensors'] = [];
        let affectedSensors: string[] = [];

        if (disasterType === 'FLOOD') {
          sensors = [
            { id: `s-${locationId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: rainVal, unit: 'mm', trend: sensorTrend, trendLabel: trend, isAnomaly: rainVal > 25, history: [10, 18, rainVal], status: rainVal > 40 ? 'CRITICAL' : rainVal > 25 ? 'WARNING' : 'NORMAL' },
            { id: `s-${locationId}-water`, name: 'Water Level', parameterKey: 'water_level', currentValue: waterVal, unit: 'm', trend: sensorTrend, trendLabel: trend, isAnomaly: waterVal > 2.6, history: [1.4, 2.0, waterVal], status: waterVal > 3.5 ? 'CRITICAL' : waterVal > 2.6 ? 'WARNING' : 'NORMAL' },
            { id: `s-${locationId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: soilVal, unit: '%', trend: sensorTrend, trendLabel: trend, isAnomaly: soilVal > 70, history: [40, 55, soilVal], status: soilVal > 80 ? 'CRITICAL' : soilVal > 65 ? 'WARNING' : 'NORMAL' },
          ];
          affectedSensors = sensors.filter((s) => s.isAnomaly || s.status !== 'NORMAL').map((s) => s.name);
        } else if (disasterType === 'LANDSLIDE') {
          sensors = [
            { id: `s-${locationId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: rainVal, unit: 'mm', trend: sensorTrend, trendLabel: trend, isAnomaly: rainVal > 22, history: [8, 16, rainVal], status: rainVal > 38 ? 'CRITICAL' : rainVal > 22 ? 'WARNING' : 'NORMAL' },
            { id: `s-${locationId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: soilVal, unit: '%', trend: sensorTrend, trendLabel: trend, isAnomaly: soilVal > 68, history: [42, 58, soilVal], status: soilVal > 82 ? 'CRITICAL' : soilVal > 68 ? 'WARNING' : 'NORMAL' },
            { id: `s-${locationId}-tilt`, name: 'Ground Tilt', parameterKey: 'ground_tilt', currentValue: tiltVal, unit: 'deg', trend: sensorTrend, trendLabel: trend, isAnomaly: tiltVal > 1.8, history: [0.6, 1.2, tiltVal], status: tiltVal > 3.2 ? 'CRITICAL' : tiltVal > 1.8 ? 'WARNING' : 'NORMAL' },
          ];
          affectedSensors = sensors.filter((s) => s.isAnomaly || s.status !== 'NORMAL').map((s) => s.name);
        } else {
          sensors = [
            { id: `s-${locationId}-accel`, name: 'Ground Acceleration', parameterKey: 'ground_acceleration', currentValue: accelVal, unit: 'g', trend: sensorTrend, trendLabel: trend, isAnomaly: accelVal > 0.10, history: [0.02, 0.06, accelVal], status: accelVal > 0.22 ? 'CRITICAL' : accelVal > 0.10 ? 'WARNING' : 'NORMAL' },
            { id: `s-${locationId}-vib`, name: 'Seismic Vibration', parameterKey: 'seismic_vibration', currentValue: Number((accelVal * 5.2).toFixed(2)), unit: 'mm/s', trend: sensorTrend, trendLabel: trend, isAnomaly: accelVal > 0.10, history: [0.1, 0.3, Number((accelVal * 5.2).toFixed(2))], status: accelVal > 0.22 ? 'CRITICAL' : accelVal > 0.10 ? 'WARNING' : 'NORMAL' },
          ];
          affectedSensors = sensors.filter((s) => s.isAnomaly || s.status !== 'NORMAL').map((s) => s.name);
        }

        const siteId = getSiteIdForLocationId(locationId);
        const knownCity = PRIMARY_MONITORED_LOCATIONS.find((l) => l.id === locationId);
        const locName = knownCity?.name || getStationShortName(locationId);

        const customPipeRes = buildPipelineResultForLocation({
          id: locationId,
          siteId,
          name: locName,
          shortName: locName,
          region: knownCity?.state || 'India',
          latitude: knownCity?.latitude ?? 12.97,
          longitude: knownCity?.longitude ?? 77.59,
          disasterType,
          severity: targetSeverity,
          status: statusLabel,
          lastUpdated: new Date().toISOString(),
          sensors,
          affectedSensors,
          trend,
          anomalyDetected: isSevere,
          anomalyCount: affectedSensors.length,
          evidenceCoverage: 100,
          explanation,
          whyExplanation: explanation,
        });

        setRawPipelineResult(customPipeRes);

        const override: Partial<MonitoredLocation> = {
          id: locationId,
          siteId,
          name: locName,
          shortName: locName,
          region: knownCity?.state || 'India',
          latitude: knownCity?.latitude ?? 12.97,
          longitude: knownCity?.longitude ?? 77.59,
          disasterType,
          severity: targetSeverity,
          status: statusLabel,
          trend,
          sensors,
          affectedSensors,
          anomalyDetected: isSevere,
          anomalyCount: affectedSensors.length,
          explanation,
          whyExplanation: explanation,
          lastUpdated: new Date().toISOString(),
          rawResult: customPipeRes,
        };

        setStationOverrides((prev) => ({
          ...prev,
          [locationId]: override,
        }));

        // Keep step indicator in sync with preset / calculated severity
        setSimStep(
          targetSeverity === 'CRITICAL' ? 4 : targetSeverity === 'WARNING' ? 3 : targetSeverity === 'MONITORING' ? 2 : 1
        );
        setSelectedLocationId(locationId);
        setSimLocationId(locationId);
        setSimDisasterType(disasterType);
        setCurrentDisasterType(disasterType);

        if (connectedRef.current) {
          const nowStr = new Date().toISOString();
          const customObs: Observation[] = sensors.map((s, idx) => ({
            observation_id: `obs-custom-${siteId}-${s.parameterKey}-${idx}`,
            site_id: siteId,
            sensor_id: s.id,
            source_id: 'SIMULATOR',
            parameter: s.parameterKey as Observation['parameter'],
            value: s.currentValue,
            unit: s.unit,
            timestamp: new Date(Date.now() - (sensors.length - idx) * 60 * 1000).toISOString(),
            received_at: nowStr,
            quality_score: 1.0,
            reliability_score: 1.0,
          }));
          evaluateDisasterPipeline(disasterType, siteId, customObs).catch(() => null);
        }

        // Prepend Live Data Log
        const newLog: HistoryEvent = {
          id: `custom-log-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
          time: formatTimeOfDay(new Date()),
          timestamp: new Date().toISOString(),
          location: locName,
          locationId,
          event: disasterType === 'FLOOD' ? 'Flood' : disasterType === 'EARTHQUAKE' ? 'Quake' : 'Landslide',
          disasterType,
          status: targetSeverity === 'CRITICAL' ? 'Danger' : targetSeverity === 'WARNING' ? 'Warning' : targetSeverity === 'MONITORING' ? 'Watch' : 'Safe',
          severity: targetSeverity,
          trend,
          description: explanation,
        };

        setDynamicHistory((prev) => [newLog, ...prev.slice(0, 49)]);
        setLastUpdated(new Date());
      } catch (err: unknown) {
        console.warn('Custom scenario error:', err);
      } finally {
        setActionLoading(false);
      }
    },
    [getStationShortName]
  );

  // Reset ALL stations back to pristine baseline normal (Active Events: 0)
  const resetAllStationsToBaseline = useCallback(() => {
    setStationOverrides({});
    setSimStep(1);
    setSimIsPlaying(false);
    refreshData(true);

    const resetLog: HistoryEvent = {
      id: `reset-${Date.now()}`,
      time: formatTimeOfDay(new Date()),
      timestamp: new Date().toISOString(),
      location: 'All 12 Stations',
      locationId: 'network-all',
      event: 'Network Reset',
      disasterType: 'FLOOD',
      status: 'Normal',
      severity: 'NORMAL',
      trend: 'Stable',
      description: 'All 12 regional monitoring stations restored to baseline normal. Active events cleared to 0.',
    };

    setDynamicHistory((prev) => [resetLog, ...prev.slice(0, 49)]);
  }, [refreshData]);

  // Simulation Player controls
  const playSimulation = () => {
    if (simStep >= simMaxSteps) {
      executeSimulationStep(1, simDisasterType, simLocationId);
    }
    setSimIsPlaying(true);
  };

  const pauseSimulation = () => {
    setSimIsPlaying(false);
  };

  const stepForwardSimulation = async () => {
    const nextStep = simStep >= simMaxSteps ? 1 : simStep + 1;
    await executeSimulationStep(nextStep, simDisasterType, simLocationId);
  };

  const stepBackwardSimulation = async () => {
    const prevStep = simStep <= 1 ? 1 : simStep - 1;
    await executeSimulationStep(prevStep, simDisasterType, simLocationId);
  };

  const resetSimulation = async () => {
    setSimIsPlaying(false);
    await executeSimulationStep(1, simDisasterType, simLocationId);
  };

  const jumpToSimulationStep = async (step: number) => {
    setSimIsPlaying(false);
    await executeSimulationStep(step, simDisasterType, simLocationId);
  };

  // Live simulation ticker effect (smooth 1.9s per stage)
  useEffect(() => {
    if (!simIsPlaying) return;

    const delay = Math.max(900, 1900 / simSpeed);
    const timer = window.setTimeout(() => {
      if (!isPlayingRef.current) return;
      if (simStep < simMaxSteps) {
        executeSimulationStep(simStep + 1, simDisasterType, simLocationId);
      } else {
        setSimIsPlaying(false);
      }
    }, delay);

    return () => window.clearTimeout(timer);
  }, [simIsPlaying, simStep, simSpeed, simDisasterType, simLocationId, executeSimulationStep]);

  // Trigger Disaster Demo (Quick One-Click)
  const triggerDisasterDemo = async (type: DisasterType, stepCount: number = 4) => {
    setSimDisasterType(type);
    const targetLoc = type === 'FLOOD' ? 'loc-bangalore' : type === 'LANDSLIDE' ? 'loc-mysore' : 'loc-wayanad';
    setSimLocationId(targetLoc);
    await executeSimulationStep(stepCount, type, targetLoc);
  };

  // Trigger Scenario Replay
  const triggerScenario = async (scenarioType: string) => {
    setActionLoading(true);
    setError(null);
    try {
      const res = await runScenario(scenarioType, 'site-01');
      setReplayResult(res);
      await refreshData(false);
      setSelectedLocationId('loc-bangalore');
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : `Failed scenario ${scenarioType}`;
      setError(msg);
    } finally {
      setActionLoading(false);
    }
  };

  // Adapt data for presentation incorporating multi-station overrides & live history
  const adapted = useMemo(() => {
    return adaptLocationsData(
      rawPipelineResult,
      rawObservations,
      currentDisasterType,
      simLocationId,
      stationOverrides,
      dynamicHistory
    );
  }, [rawPipelineResult, rawObservations, currentDisasterType, simLocationId, stationOverrides, dynamicHistory]);

  // Apply filters to locations
  const filteredLocations = useMemo(() => {
    return adapted.locations.filter((loc) => {
      // Disaster filter
      if (filterDisaster !== 'ALL' && loc.disasterType !== filterDisaster) {
        return false;
      }
      // Severity filter
      if (filterSeverity !== 'ALL') {
        if (filterSeverity === 'NORMAL' && loc.severity !== 'NORMAL' && loc.severity !== 'MONITORING') {
          return false;
        }
        if (filterSeverity === 'WARNING' && loc.severity !== 'WARNING') {
          return false;
        }
        if (filterSeverity === 'CRITICAL' && loc.severity !== 'CRITICAL') {
          return false;
        }
      }
      return true;
    });
  }, [adapted.locations, filterDisaster, filterSeverity]);

  // Selected location (returns real city data even for cities outside the base 12)
  const selectedLocation = useMemo(() => {
    if (!selectedLocationId) return adapted.locations[0] || null;
    const found = adapted.locations.find((l) => l.id === selectedLocationId);
    if (found) return found;
    const city = PRIMARY_MONITORED_LOCATIONS.find((c) => c.id === selectedLocationId);
    if (city) {
      const sev: SeverityLevel =
        city.risk === 'CRITICAL' ? 'CRITICAL' : city.risk === 'WARNING' ? 'WARNING' : city.risk === 'WATCH' ? 'MONITORING' : 'NORMAL';
      return {
        id: city.id,
        siteId: city.siteId,
        name: city.name,
        shortName: city.name,
        region: city.state,
        latitude: city.latitude,
        longitude: city.longitude,
        disasterType: city.disasterType,
        severity: sev,
        status: city.risk,
        lastUpdated: new Date().toISOString(),
        sensors: [
          { id: `s-${city.id}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: city.rainfall, unit: 'mm', trend: 'STABLE' as const, trendLabel: 'Stable', isAnomaly: false, history: [city.rainfall * 0.85, city.rainfall * 0.9, city.rainfall * 0.95, city.rainfall], status: 'NORMAL' as const },
          { id: `s-${city.id}-water`, name: 'Water Level', parameterKey: 'water_level', currentValue: city.waterLevel, unit: 'm', trend: 'STABLE' as const, trendLabel: 'Stable', isAnomaly: false, history: [city.waterLevel * 0.9, city.waterLevel * 0.95, city.waterLevel * 0.98, city.waterLevel], status: 'NORMAL' as const },
          { id: `s-${city.id}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: city.soilMoisture, unit: '%', trend: 'STABLE' as const, trendLabel: 'Stable', isAnomaly: false, history: [city.soilMoisture - 3, city.soilMoisture - 2, city.soilMoisture - 1, city.soilMoisture], status: 'NORMAL' as const },
        ],
        affectedSensors: [],
        trend: 'Stable' as const,
        anomalyDetected: false,
        anomalyCount: 0,
        evidenceCoverage: 100,
        explanation: 'All readings are normal right now.',
        whyExplanation: 'All readings are normal right now.',
        rawResult: null,
      };
    }
    return adapted.locations[0] || null;
  }, [adapted.locations, selectedLocationId]);

  // Open location details
  const openLocationDetails = (locationId: string) => {
    setSelectedLocationId(locationId);
    setIsLocationModalOpen(true);
  };

  return {
    connected,
    loading,
    actionLoading,
    error,
    lastUpdated,
    autoRefresh,
    setAutoRefresh,
    refreshData: () => refreshData(true),

    filterDisaster,
    setFilterDisaster,
    filterSeverity,
    setFilterSeverity,
    selectedLocationId,
    setSelectedLocationId,
    selectedLocation,

    isLocationModalOpen,
    setIsLocationModalOpen,
    isTechDrawerOpen,
    setIsTechDrawerOpen,
    openLocationDetails,

    locations: adapted.locations,
    filteredLocations,
    activeEvents: adapted.activeEvents,
    summaryStats: adapted.summaryStats,
    disasterSummaries: adapted.disasterSummaries,
    historyEvents: adapted.historyEvents,

    rawPipelineResult,
    rawObservations,
    scenarios,
    replayResult,

    // Live Simulation Player
    simDisasterType,
    setSimDisasterType,
    simLocationId,
    setSimLocationId,
    simStep,
    simMaxSteps,
    simIsPlaying,
    simSpeed,
    setSimSpeed,
    playSimulation,
    pauseSimulation,
    stepForwardSimulation,
    stepBackwardSimulation,
    resetSimulation,
    resetAllStationsToBaseline,
    jumpToSimulationStep,
    applyCustomScenario,

    triggerDisasterDemo,
    triggerScenario,
  };
}
