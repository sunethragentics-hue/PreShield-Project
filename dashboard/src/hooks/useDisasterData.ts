import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import {
  fetchLatestPipelineResult,
  fetchObservations,
  fetchScenarios,
  runScenario,
  runDisasterDemo,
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
        fetchLatestPipelineResult().catch((e) => {
          console.warn('Pipeline fetch error, using baseline fallback:', e);
          return null;
        }),
        fetchObservations('site-01', 50).catch(() => []),
        fetchScenarios().catch(() => []),
      ]);

      if (pipeRes) {
        setRawPipelineResult(pipeRes);
        if (pipeRes.disaster_type) {
          setCurrentDisasterType(pipeRes.disaster_type);
        }
      }
      setRawObservations(obsRes);
      if (scRes.length > 0) setScenarios(scRes);

      setConnected(true);
      setError(null);
      setLastUpdated(new Date());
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

  // Helper to map station ID to station name
  const getStationShortName = useCallback((locId: string) => {
    const map: Record<string, string> = {
      'loc-bangalore': 'Bangalore',
      'loc-mysore': 'Mysore',
      'loc-wayanad': 'Wayanad',
      'loc-mangalore': 'Mangalore',
      'loc-tumkur': 'Tumkur',
      'loc-coorg': 'Coorg',
      'loc-shimoga': 'Shimoga',
      'loc-hassan': 'Hassan',
      'loc-ooty': 'Ooty',
      'loc-belgaum': 'Belgaum',
      'loc-udupi': 'Udupi',
      'loc-chikmagalur': 'Chikmagalur',
    };
    return map[locId] || 'Station';
  }, []);

  // Execute a specific simulation step through real backend APIs & update state dynamically
  const executeSimulationStep = useCallback(
    async (step: number, disaster: DisasterType = simDisasterType, locId: string = simLocationId) => {
      setActionLoading(true);
      setError(null);
      try {
        const siteId = getSiteIdForLocationId(locId);

        // 1. Fetch synthetic observations for this step count from simulator
        let obs: Observation[] = [];
        try {
          obs = await fetchDisasterObservations(disaster, siteId, step);
        } catch {
          obs = [];
        }

        // 2. Evaluate analytical pipeline
        let pipeRes: PipelineResult | null = null;
        try {
          pipeRes = await evaluateDisasterPipeline(disaster, siteId, obs);
        } catch {
          try {
            pipeRes = await runDisasterDemo(disaster, siteId, step);
          } catch {
            pipeRes = null;
          }
        }

        setRawObservations(obs);
        setCurrentDisasterType(disaster);
        setSimStep(step);
        setSelectedLocationId(locId);

        // 3. Determine severity and parameters for this step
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
          explanation = 'Telemetry values steady within standard baseline variance.';
          if (disaster === 'FLOOD') {
            sensorTelemetry = [
              { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 6.2, unit: 'mm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [5.8, 6.0, 6.2], status: 'NORMAL' },
              { id: `s-${locId}-water`, name: 'Water Level', parameterKey: 'water_level', currentValue: 1.2, unit: 'm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [1.1, 1.2, 1.2], status: 'NORMAL' },
              { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 38.0, unit: '%', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [36, 37, 38], status: 'NORMAL' },
            ];
          } else if (disaster === 'LANDSLIDE') {
            sensorTelemetry = [
              { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 5.0, unit: 'mm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [4.5, 4.8, 5.0], status: 'NORMAL' },
              { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 42.0, unit: '%', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [40, 41, 42], status: 'NORMAL' },
              { id: `s-${locId}-tilt`, name: 'Ground Tilt', parameterKey: 'ground_tilt', currentValue: 0.6, unit: 'deg', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [0.5, 0.6, 0.6], status: 'NORMAL' },
            ];
          } else {
            sensorTelemetry = [
              { id: `s-${locId}-accel`, name: 'Ground Acceleration', parameterKey: 'ground_acceleration', currentValue: 0.02, unit: 'g', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [0.01, 0.02], status: 'NORMAL' },
              { id: `s-${locId}-vib`, name: 'Seismic Vibration', parameterKey: 'seismic_vibration', currentValue: 0.12, unit: 'mm/s', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [0.08, 0.12], status: 'NORMAL' },
            ];
          }
        } else if (step === 2) {
          targetSeverity = 'MONITORING';
          statusLabel = 'ADVISORY';
          trend = 'Rising';
          explanation = 'Early precipitation/seismic uptick detected. Pre-alert advisory initiated.';
          affectedSensors = disaster === 'FLOOD' ? ['Rainfall'] : disaster === 'LANDSLIDE' ? ['Soil Moisture'] : ['Ground Acceleration'];
          if (disaster === 'FLOOD') {
            sensorTelemetry = [
              { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 18.5, unit: 'mm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [6.2, 12.0, 18.5], status: 'MONITORING' },
              { id: `s-${locId}-water`, name: 'Water Level', parameterKey: 'water_level', currentValue: 2.1, unit: 'm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [1.2, 1.6, 2.1], status: 'NORMAL' },
              { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 54.0, unit: '%', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [38, 46, 54], status: 'NORMAL' },
            ];
          } else if (disaster === 'LANDSLIDE') {
            sensorTelemetry = [
              { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 18.0, unit: 'mm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [5.0, 11.0, 18.0], status: 'NORMAL' },
              { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 56.0, unit: '%', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [42, 49, 56], status: 'MONITORING' },
              { id: `s-${locId}-tilt`, name: 'Ground Tilt', parameterKey: 'ground_tilt', currentValue: 1.2, unit: 'deg', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [0.6, 0.9, 1.2], status: 'NORMAL' },
            ];
          } else {
            sensorTelemetry = [
              { id: `s-${locId}-accel`, name: 'Ground Acceleration', parameterKey: 'ground_acceleration', currentValue: 0.06, unit: 'g', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [0.02, 0.04, 0.06], status: 'MONITORING' },
              { id: `s-${locId}-vib`, name: 'Seismic Vibration', parameterKey: 'seismic_vibration', currentValue: 0.35, unit: 'mm/s', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [0.12, 0.22, 0.35], status: 'NORMAL' },
            ];
          }
        } else if (step === 3) {
          targetSeverity = 'WARNING';
          statusLabel = 'WARNING';
          trend = 'Rising';
          explanation = 'Hydrological safety thresholds breached. Rapid accumulation observed. Action window: ~90 min.';
          affectedSensors = disaster === 'FLOOD' ? ['Rainfall', 'Water Level'] : disaster === 'LANDSLIDE' ? ['Rainfall', 'Soil Moisture', 'Ground Tilt'] : ['Ground Acceleration', 'Seismic Vibration'];
          if (disaster === 'FLOOD') {
            sensorTelemetry = [
              { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 36.0, unit: 'mm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [12, 22, 36], status: 'WARNING' },
              { id: `s-${locId}-water`, name: 'Water Level', parameterKey: 'water_level', currentValue: 3.1, unit: 'm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [1.6, 2.3, 3.1], status: 'WARNING' },
              { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 72.0, unit: '%', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [46, 58, 72], status: 'NORMAL' },
            ];
          } else if (disaster === 'LANDSLIDE') {
            sensorTelemetry = [
              { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 32.0, unit: 'mm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [10, 20, 32], status: 'WARNING' },
              { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 74.0, unit: '%', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [48, 62, 74], status: 'WARNING' },
              { id: `s-${locId}-tilt`, name: 'Ground Tilt', parameterKey: 'ground_tilt', currentValue: 2.4, unit: 'deg', trend: 'RISING', trendLabel: 'Rising', isAnomaly: false, history: [0.8, 1.5, 2.4], status: 'NORMAL' },
            ];
          } else {
            sensorTelemetry = [
              { id: `s-${locId}-accel`, name: 'Ground Acceleration', parameterKey: 'ground_acceleration', currentValue: 0.14, unit: 'g', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [0.04, 0.08, 0.14], status: 'WARNING' },
              { id: `s-${locId}-vib`, name: 'Seismic Vibration', parameterKey: 'seismic_vibration', currentValue: 0.82, unit: 'mm/s', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [0.2, 0.5, 0.82], status: 'WARNING' },
            ];
          }
        } else {
          // step === 4: Critical
          targetSeverity = 'CRITICAL';
          statusLabel = 'CRITICAL';
          trend = 'Rising';
          explanation = 'Severe anomalous surge across all primary sensors. Immediate pre-disaster action window active (~45 min).';
          affectedSensors = disaster === 'FLOOD' ? ['Rainfall', 'Water Level', 'Soil Moisture'] : disaster === 'LANDSLIDE' ? ['Soil Moisture', 'Ground Tilt', 'Rainfall'] : ['Ground Acceleration', 'Seismic Vibration'];
          if (disaster === 'FLOOD') {
            sensorTelemetry = [
              { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 58.5, unit: 'mm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [18, 32, 45, 58.5], status: 'CRITICAL' },
              { id: `s-${locId}-water`, name: 'Water Level', parameterKey: 'water_level', currentValue: 4.2, unit: 'm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [2.1, 2.9, 3.6, 4.2], status: 'CRITICAL' },
              { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 86.0, unit: '%', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [54, 68, 77, 86], status: 'CRITICAL' },
            ];
          } else if (disaster === 'LANDSLIDE') {
            sensorTelemetry = [
              { id: `s-${locId}-rain`, name: 'Rainfall', parameterKey: 'rainfall', currentValue: 48.0, unit: 'mm', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [16, 28, 38, 48], status: 'CRITICAL' },
              { id: `s-${locId}-soil`, name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 88.0, unit: '%', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [56, 68, 79, 88], status: 'CRITICAL' },
              { id: `s-${locId}-tilt`, name: 'Ground Tilt', parameterKey: 'ground_tilt', currentValue: 4.1, unit: 'deg', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [1.2, 2.1, 3.1, 4.1], status: 'CRITICAL' },
            ];
          } else {
            sensorTelemetry = [
              { id: `s-${locId}-accel`, name: 'Ground Acceleration', parameterKey: 'ground_acceleration', currentValue: 0.32, unit: 'g', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [0.06, 0.14, 0.22, 0.32], status: 'CRITICAL' },
              { id: `s-${locId}-vib`, name: 'Seismic Vibration', parameterKey: 'seismic_vibration', currentValue: 1.65, unit: 'mm/s', trend: 'RISING', trendLabel: 'Rising', isAnomaly: true, history: [0.35, 0.75, 1.2, 1.65], status: 'CRITICAL' },
            ];
          }
        }

        // 4. Ensure pipeline result is generated and stored
        if (!pipeRes) {
          pipeRes = buildPipelineResultForLocation({
            id: locId,
            siteId,
            name: getStationShortName(locId),
            shortName: getStationShortName(locId),
            region: 'Regional Mesh',
            latitude: 12.97,
            longitude: 77.59,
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
        }
        setRawPipelineResult(pipeRes);

        // Update station override in state with full rawResult
        const stationOverride: Partial<MonitoredLocation> = {
          id: locId,
          siteId,
          disasterType: disaster,
          severity: targetSeverity,
          status: statusLabel,
          trend,
          sensors: sensorTelemetry,
          affectedSensors,
          anomalyDetected: targetSeverity === 'CRITICAL' || targetSeverity === 'WARNING',
          anomalyCount: targetSeverity === 'CRITICAL' ? 3 : targetSeverity === 'WARNING' ? 2 : targetSeverity === 'MONITORING' ? 1 : 0,
          explanation,
          whyExplanation: explanation,
          lastUpdated: new Date().toISOString(),
          rawResult: pipeRes,
        };

        setStationOverrides((prev) => ({
          ...prev,
          [locId]: stationOverride,
        }));

        // 5. Append Live Data Log to History
        const locName = getStationShortName(locId);
        const sensorSummary = sensorTelemetry.map((s) => `${s.name}: ${s.currentValue}${s.unit}`).join(', ');
        const stepState = step === 1 ? 'S0 (Baseline)' : step === 2 ? 'S1 (Advisory)' : step === 3 ? 'S3 (Warning)' : 'S4 (Critical)';

        const newLog: HistoryEvent = {
          id: `sim-log-${Date.now()}-${Math.random().toString(36).substr(2, 4)}`,
          time: formatTimeOfDay(new Date()),
          timestamp: new Date().toISOString(),
          location: locName,
          locationId: locId,
          event: disaster === 'FLOOD' ? 'Flood' : disaster === 'EARTHQUAKE' ? 'Earthquake' : 'Landslide',
          disasterType: disaster,
          status: step === 1 ? 'Normal' : step === 2 ? 'Advisory' : step === 3 ? 'Warning' : 'Critical',
          severity: targetSeverity,
          trend,
          description: `${sensorSummary} | State: ${stepState} | ${explanation}`,
        };

        setDynamicHistory((prev) => [newLog, ...prev.slice(0, 49)]);

        // 6. Ingest canonical observations into backend database
        if (obs.length > 0) {
          ingestObservationBatch(obs).catch((e) => {
            console.warn('Backend observation batch persistence note:', e);
          });
        }

        setConnected(true);
        setLastUpdated(new Date());
      } catch (err: unknown) {
        console.warn('Simulation execution note:', err);
      } finally {
        setActionLoading(false);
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
        let stateCode = 'S0';
        let explanation = '';
        let rainVal = rainfall ?? (disasterType === 'FLOOD' ? 6.2 : 5.0);
        let waterVal = waterLevel ?? 1.2;
        let soilVal = soilMoisture ?? 38.0;
        let tiltVal = groundTilt ?? 0.6;
        let accelVal = groundAcceleration ?? 0.02;

        if (severityPreset === 'CRITICAL') {
          targetSeverity = 'CRITICAL';
          statusLabel = 'CRITICAL';
          stateCode = 'S4';
          rainVal = rainfall ?? 58.0;
          waterVal = waterLevel ?? 4.2;
          soilVal = soilMoisture ?? 86.0;
          tiltVal = groundTilt ?? 4.2;
          accelVal = groundAcceleration ?? 0.32;
          explanation = 'Critical pre-disaster state triggered by user scenario. Immediate action window active (~45 min).';
        } else if (severityPreset === 'WARNING') {
          targetSeverity = 'WARNING';
          statusLabel = 'WARNING';
          stateCode = 'S3';
          rainVal = rainfall ?? 36.0;
          waterVal = waterLevel ?? 3.1;
          soilVal = soilMoisture ?? 72.0;
          tiltVal = groundTilt ?? 2.4;
          accelVal = groundAcceleration ?? 0.14;
          explanation = 'Hazard warning threshold breached. Early intervention window (~90 min).';
        } else if (severityPreset === 'ADVISORY') {
          targetSeverity = 'MONITORING';
          statusLabel = 'ADVISORY';
          stateCode = 'S1';
          rainVal = rainfall ?? 18.0;
          waterVal = waterLevel ?? 2.1;
          soilVal = soilMoisture ?? 54.0;
          tiltVal = groundTilt ?? 1.2;
          accelVal = groundAcceleration ?? 0.06;
          explanation = 'Early advisory criteria met. Monitored sensor trends elevated above variance.';
        } else if (severityPreset === 'BASELINE') {
          targetSeverity = 'NORMAL';
          statusLabel = 'NORMAL';
          stateCode = 'S0';
          rainVal = rainfall ?? 6.0;
          waterVal = waterLevel ?? 1.2;
          soilVal = soilMoisture ?? 36.0;
          tiltVal = groundTilt ?? 0.6;
          accelVal = groundAcceleration ?? 0.02;
          explanation = 'Station telemetry returned to baseline nominal parameters.';
        } else {
          // Dynamic calculation from raw sliders
          const isCritical =
            rainVal >= 42 || waterVal >= 3.6 || soilVal >= 80 || tiltVal >= 3.2 || accelVal >= 0.22;
          const isWarning =
            rainVal >= 25 || waterVal >= 2.6 || soilVal >= 65 || tiltVal >= 1.8 || accelVal >= 0.10;
          const isAdvisory =
            rainVal >= 14 || waterVal >= 1.9 || soilVal >= 50 || tiltVal >= 1.0 || accelVal >= 0.04;

          if (isCritical) {
            targetSeverity = 'CRITICAL';
            statusLabel = 'CRITICAL';
            stateCode = 'S4';
            explanation = 'Custom scenario sensor parameters exceed critical hazard boundary. Immediate intervention window active.';
          } else if (isWarning) {
            targetSeverity = 'WARNING';
            statusLabel = 'WARNING';
            stateCode = 'S3';
            explanation = 'Custom parameters breached early warning threshold. Predictive action window active.';
          } else if (isAdvisory) {
            targetSeverity = 'MONITORING';
            statusLabel = 'ADVISORY';
            stateCode = 'S1';
            explanation = 'Custom parameters within early advisory margin.';
          } else {
            targetSeverity = 'NORMAL';
            statusLabel = 'NORMAL';
            stateCode = 'S0';
            explanation = 'Custom parameters operate within standard baseline variance.';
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
        let customPipeRes: PipelineResult | null = null;
        try {
          const nowStr = new Date().toISOString();
          const customObs: Observation[] = sensors.map((s, idx) => ({
            observation_id: `obs-custom-${siteId}-${s.parameterKey}-${idx}`,
            site_id: siteId,
            sensor_id: s.id,
            source_id: 'SIMULATOR',
            parameter: s.parameterKey as any,
            value: s.currentValue,
            unit: s.unit,
            timestamp: new Date(Date.now() - (sensors.length - idx) * 60 * 1000).toISOString(),
            received_at: nowStr,
            quality_score: 1.0,
            reliability_score: 1.0,
          }));
          customPipeRes = await evaluateDisasterPipeline(disasterType, siteId, customObs);
        } catch {
          customPipeRes = null;
        }

        if (!customPipeRes) {
          customPipeRes = buildPipelineResultForLocation({
            id: locationId,
            siteId,
            name: getStationShortName(locationId),
            shortName: getStationShortName(locationId),
            region: 'Regional Mesh',
            latitude: 12.97,
            longitude: 77.59,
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
        }

        setRawPipelineResult(customPipeRes);

        const override: Partial<MonitoredLocation> = {
          id: locationId,
          siteId,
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

        setSelectedLocationId(locationId);
        setSimLocationId(locationId);
        setSimDisasterType(disasterType);

        // Prepend Live Data Log
        const locName = getStationShortName(locationId);
        const sensorSummary = sensors.map((s) => `${s.name}: ${s.currentValue}${s.unit}`).join(', ');

        const newLog: HistoryEvent = {
          id: `custom-log-${Date.now()}-${Math.random().toString(36).substr(2, 4)}`,
          time: formatTimeOfDay(new Date()),
          timestamp: new Date().toISOString(),
          location: locName,
          locationId,
          event: disasterType === 'FLOOD' ? 'Flood' : disasterType === 'EARTHQUAKE' ? 'Earthquake' : 'Landslide',
          disasterType,
          status: statusLabel,
          severity: targetSeverity,
          trend,
          description: `${sensorSummary} | State: ${stateCode} | ${explanation}`,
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
    setSimIsPlaying(true);
    if (simStep >= simMaxSteps) {
      setSimStep(1);
      executeSimulationStep(1);
    }
  };

  const pauseSimulation = () => {
    setSimIsPlaying(false);
  };

  const stepForwardSimulation = async () => {
    const nextStep = simStep >= simMaxSteps ? 1 : simStep + 1;
    await executeSimulationStep(nextStep);
  };

  const stepBackwardSimulation = async () => {
    const prevStep = simStep <= 1 ? 1 : simStep - 1;
    await executeSimulationStep(prevStep);
  };

  const resetSimulation = async () => {
    setSimIsPlaying(false);
    await executeSimulationStep(1);
  };

  const jumpToSimulationStep = async (step: number) => {
    setSimIsPlaying(false);
    await executeSimulationStep(step);
  };

  // Live simulation ticker effect
  useEffect(() => {
    if (!simIsPlaying) return;

    const delay = Math.max(1000, 2400 / simSpeed);
    const timer = window.setTimeout(async () => {
      if (!isPlayingRef.current) return;
      if (simStep < simMaxSteps) {
        await executeSimulationStep(simStep + 1);
      } else {
        // Reached end step, pause
        setSimIsPlaying(false);
      }
    }, delay);

    return () => window.clearTimeout(timer);
  }, [simIsPlaying, simStep, simSpeed, executeSimulationStep]);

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

  // Selected location
  const selectedLocation = useMemo(() => {
    if (!selectedLocationId) return adapted.locations[0] || null;
    return adapted.locations.find((l) => l.id === selectedLocationId) || adapted.locations[0] || null;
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
