import type {
  PipelineResult,
  Observation,
  DisasterType,
  StateLevel,
} from '../api/types';
import type {
  MonitoredLocation,
  ActiveEvent,
  HistoryEvent,
  DisasterCategorySummary,
  SummaryStats,
  SeverityLevel,
} from '../types/dashboard';
import { formatRelativeTime, formatTimeOfDay } from './formatters';
import { buildPipelineResultForLocation } from './pipelineGenerator';

// Base regional monitoring network across Southern India river basins & slope zones (All starting at pristine NORMAL baseline)
const BASE_REGIONAL_LOCATIONS: Array<Omit<MonitoredLocation, 'rawResult'>> = [
  {
    id: 'loc-bangalore',
    siteId: 'site-01',
    name: 'Bangalore Urban Basin',
    shortName: 'Bangalore',
    region: 'Karnataka',
    latitude: 12.9716,
    longitude: 77.5946,
    disasterType: 'FLOOD',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 2 * 60 * 1000).toISOString(),
    sensors: [
      {
        id: 's-blr-rain',
        name: 'Rainfall',
        parameterKey: 'rainfall',
        currentValue: 5.5,
        unit: 'mm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [5.0, 5.2, 5.4, 5.5, 5.5],
        status: 'NORMAL',
      },
      {
        id: 's-blr-water',
        name: 'Water Level',
        parameterKey: 'water_level',
        currentValue: 1.2,
        unit: 'm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [1.1, 1.2, 1.2, 1.2, 1.2],
        status: 'NORMAL',
      },
      {
        id: 's-blr-soil',
        name: 'Soil Moisture',
        parameterKey: 'soil_moisture',
        currentValue: 36.0,
        unit: '%',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [35, 35, 36, 36, 36],
        status: 'NORMAL',
      },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'All hydrological indicators within nominal baseline variance.',
    whyExplanation:
      'Catchment river discharge and precipitation operating at normal seasonal baseline.',
  },
  {
    id: 'loc-mysore',
    siteId: 'SITE_MYS_02',
    name: 'Mysore River Basin',
    shortName: 'Mysore',
    region: 'Karnataka',
    latitude: 12.2958,
    longitude: 76.6394,
    disasterType: 'LANDSLIDE',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 8 * 60 * 1000).toISOString(),
    sensors: [
      {
        id: 's-mys-rain',
        name: 'Rainfall',
        parameterKey: 'rainfall',
        currentValue: 4.8,
        unit: 'mm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [4.2, 4.5, 4.6, 4.8, 4.8],
        status: 'NORMAL',
      },
      {
        id: 's-mys-soil',
        name: 'Soil Moisture',
        parameterKey: 'soil_moisture',
        currentValue: 41.0,
        unit: '%',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [39, 40, 40, 41, 41],
        status: 'NORMAL',
      },
      {
        id: 's-mys-tilt',
        name: 'Ground Tilt',
        parameterKey: 'ground_tilt',
        currentValue: 0.6,
        unit: 'deg',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [0.5, 0.5, 0.6, 0.6, 0.6],
        status: 'NORMAL',
      },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Soil and tilt parameters operating within expected seasonal bounds.',
    whyExplanation:
      'Zero slope instability or anomalous precipitation observed.',
  },
  {
    id: 'loc-wayanad',
    siteId: 'SITE_WYD_03',
    name: 'Wayanad Ghats Slope',
    shortName: 'Wayanad',
    region: 'Kerala / Border',
    latitude: 11.6854,
    longitude: 76.132,
    disasterType: 'LANDSLIDE',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 15 * 60 * 1000).toISOString(),
    sensors: [
      {
        id: 's-wyd-rain',
        name: 'Rainfall',
        parameterKey: 'rainfall',
        currentValue: 6.2,
        unit: 'mm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [5.5, 5.8, 6.0, 6.2, 6.2],
        status: 'NORMAL',
      },
      {
        id: 's-wyd-soil',
        name: 'Soil Moisture',
        parameterKey: 'soil_moisture',
        currentValue: 44.0,
        unit: '%',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [42, 43, 43, 44, 44],
        status: 'NORMAL',
      },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Highland slope stability confirmed; soil saturation within safe threshold.',
    whyExplanation:
      'Ghats slope telemetry within baseline historical bounds.',
  },
  {
    id: 'loc-mangalore',
    siteId: 'SITE_MNG_04',
    name: 'Mangalore Coastal Plain',
    shortName: 'Mangalore',
    region: 'Coastal Karnataka',
    latitude: 12.9141,
    longitude: 74.856,
    disasterType: 'FLOOD',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 4 * 60 * 1000).toISOString(),
    sensors: [
      {
        id: 's-mng-rain',
        name: 'Rainfall',
        parameterKey: 'rainfall',
        currentValue: 7.5,
        unit: 'mm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [6.8, 7.0, 7.2, 7.5, 7.5],
        status: 'NORMAL',
      },
      {
        id: 's-mng-water',
        name: 'Water Level',
        parameterKey: 'water_level',
        currentValue: 1.3,
        unit: 'm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [1.2, 1.2, 1.3, 1.3, 1.3],
        status: 'NORMAL',
      },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Coastal drainage operating normally; river stage nominal.',
    whyExplanation:
      'No anomalous surge; water discharge clear and within baseline bounds.',
  },
  {
    id: 'loc-tumkur',
    siteId: 'SITE_TMK_05',
    name: 'Tumkur North Catchment',
    shortName: 'Tumkur',
    region: 'Karnataka',
    latitude: 13.3379,
    longitude: 77.1173,
    disasterType: 'FLOOD',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 25 * 60 * 1000).toISOString(),
    sensors: [
      {
        id: 's-tmk-rain',
        name: 'Rainfall',
        parameterKey: 'rainfall',
        currentValue: 4.5,
        unit: 'mm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [5, 4.8, 4.2, 4.6, 4.5],
        status: 'NORMAL',
      },
      {
        id: 's-tmk-water',
        name: 'Water Level',
        parameterKey: 'water_level',
        currentValue: 1.2,
        unit: 'm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [1.1, 1.2, 1.2, 1.2, 1.2],
        status: 'NORMAL',
      },
      {
        id: 's-tmk-soil',
        name: 'Soil Moisture',
        parameterKey: 'soil_moisture',
        currentValue: 38.0,
        unit: '%',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [35, 36, 37, 38, 38],
        status: 'NORMAL',
      },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'All sensor telemetry within normal seasonal baseline variance.',
    whyExplanation: 'Catchment hydrology steady with no anomalous discharge or precipitation.',
  },
  {
    id: 'loc-coorg',
    siteId: 'SITE_CRG_06',
    name: 'Coorg Highland Watershed',
    shortName: 'Coorg',
    region: 'Karnataka',
    latitude: 12.4244,
    longitude: 75.7382,
    disasterType: 'LANDSLIDE',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 30 * 60 * 1000).toISOString(),
    sensors: [
      {
        id: 's-crg-rain',
        name: 'Rainfall',
        parameterKey: 'rainfall',
        currentValue: 8.2,
        unit: 'mm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [6, 7, 7.5, 8.0, 8.2],
        status: 'NORMAL',
      },
      {
        id: 's-crg-soil',
        name: 'Soil Moisture',
        parameterKey: 'soil_moisture',
        currentValue: 46.0,
        unit: '%',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [44, 45, 45, 46, 46],
        status: 'NORMAL',
      },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Watershed stable; standard monitoring active.',
    whyExplanation: 'Hill slope telemetry within expected baseline bounds.',
  },
  {
    id: 'loc-shimoga',
    siteId: 'SITE_SMG_07',
    name: 'Shimoga Tunga Basin',
    shortName: 'Shimoga',
    region: 'Karnataka',
    latitude: 13.9299,
    longitude: 75.5681,
    disasterType: 'FLOOD',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 35 * 60 * 1000).toISOString(),
    sensors: [
      {
        id: 's-smg-rain',
        name: 'Rainfall',
        parameterKey: 'rainfall',
        currentValue: 3.1,
        unit: 'mm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [3.5, 3.4, 3.2, 3.1, 3.1],
        status: 'NORMAL',
      },
      {
        id: 's-smg-water',
        name: 'Water Level',
        parameterKey: 'water_level',
        currentValue: 1.4,
        unit: 'm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [1.4, 1.4, 1.4, 1.4, 1.4],
        status: 'NORMAL',
      },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Dam reservoir inflow and downstream discharge normal.',
    whyExplanation: 'All hydrological indicators stable with zero threshold alerts.',
  },
  {
    id: 'loc-hassan',
    siteId: 'SITE_HSN_08',
    name: 'Hassan Hemavathi Catchment',
    shortName: 'Hassan',
    region: 'Karnataka',
    latitude: 13.0033,
    longitude: 76.1004,
    disasterType: 'FLOOD',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 40 * 60 * 1000).toISOString(),
    sensors: [
      {
        id: 's-hsn-water',
        name: 'Water Level',
        parameterKey: 'water_level',
        currentValue: 1.1,
        unit: 'm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [1.0, 1.1, 1.1, 1.1, 1.1],
        status: 'NORMAL',
      },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'River flow nominal.',
    whyExplanation: 'Telemetry confirms normal water body equilibrium.',
  },
  {
    id: 'loc-ooty',
    siteId: 'SITE_OTY_09',
    name: 'Ooty Nilgiris Highland',
    shortName: 'Ooty',
    region: 'Tamil Nadu / Border',
    latitude: 11.4102,
    longitude: 76.695,
    disasterType: 'LANDSLIDE',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 45 * 60 * 1000).toISOString(),
    sensors: [
      {
        id: 's-oty-rain',
        name: 'Rainfall',
        parameterKey: 'rainfall',
        currentValue: 5.0,
        unit: 'mm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [4, 5, 5, 5, 5],
        status: 'NORMAL',
      },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Highland slope stability confirmed.',
    whyExplanation: 'No anomalous geological or hydrological conditions observed.',
  },
  {
    id: 'loc-belgaum',
    siteId: 'SITE_BLG_10',
    name: 'Belgaum Malaprabha Basin',
    shortName: 'Belgaum',
    region: 'Karnataka',
    latitude: 15.8497,
    longitude: 74.4977,
    disasterType: 'FLOOD',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 50 * 60 * 1000).toISOString(),
    sensors: [
      {
        id: 's-blg-water',
        name: 'Water Level',
        parameterKey: 'water_level',
        currentValue: 1.3,
        unit: 'm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [1.2, 1.3, 1.3, 1.3, 1.3],
        status: 'NORMAL',
      },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Basin parameters nominal.',
    whyExplanation: 'All river levels at normal seasonal baselines.',
  },
  {
    id: 'loc-udupi',
    siteId: 'SITE_UDP_11',
    name: 'Udupi Coastal Drainage',
    shortName: 'Udupi',
    region: 'Coastal Karnataka',
    latitude: 13.3409,
    longitude: 74.7421,
    disasterType: 'FLOOD',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 55 * 60 * 1000).toISOString(),
    sensors: [
      {
        id: 's-udp-rain',
        name: 'Rainfall',
        parameterKey: 'rainfall',
        currentValue: 6.0,
        unit: 'mm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [8, 7, 6.5, 6, 6],
        status: 'NORMAL',
      },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Coastal drainage operating normally.',
    whyExplanation: 'Precipitation tapering off; water runoff unobstructed.',
  },
  {
    id: 'loc-chikmagalur',
    siteId: 'SITE_CKM_12',
    name: 'Chikmagalur Bhadra Basin',
    shortName: 'Chikmagalur',
    region: 'Karnataka',
    latitude: 13.3161,
    longitude: 75.772,
    disasterType: 'FLOOD',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 60 * 60 * 1000).toISOString(),
    sensors: [
      {
        id: 's-ckm-rain',
        name: 'Rainfall',
        parameterKey: 'rainfall',
        currentValue: 7.2,
        unit: 'mm',
        trend: 'STABLE',
        trendLabel: 'Stable',
        isAnomaly: false,
        history: [6, 6.5, 7, 7.2, 7.2],
        status: 'NORMAL',
      },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Catchment river discharge steady.',
    whyExplanation: 'Standard conditions across all Bhadra feeder streams.',
  },
  {
    id: 'loc-mumbai',
    siteId: 'SITE_MUM_13',
    name: 'Mumbai Coastal Plain',
    shortName: 'Mumbai',
    region: 'Maharashtra',
    latitude: 19.076,
    longitude: 72.8777,
    disasterType: 'FLOOD',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 10 * 60 * 1000).toISOString(),
    sensors: [
      { id: 's-mum-rain', name: 'Rainfall', parameterKey: 'rainfall', currentValue: 6.0, unit: 'mm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [5.0, 5.5, 6.0], status: 'NORMAL' },
      { id: 's-mum-water', name: 'Water Level', parameterKey: 'water_level', currentValue: 1.2, unit: 'm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [1.1, 1.2, 1.2], status: 'NORMAL' },
      { id: 's-mum-soil', name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 44.0, unit: '%', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [40, 42, 44], status: 'NORMAL' },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Urban drainage channels operating at baseline discharge.',
    whyExplanation: 'Tidal surge within normal limits; zero flood telemetry anomalies.',
  },
  {
    id: 'loc-delhi',
    siteId: 'SITE_DEL_14',
    name: 'Delhi Yamuna Basin',
    shortName: 'New Delhi',
    region: 'Delhi',
    latitude: 28.6139,
    longitude: 77.209,
    disasterType: 'FLOOD',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 12 * 60 * 1000).toISOString(),
    sensors: [
      { id: 's-del-rain', name: 'Rainfall', parameterKey: 'rainfall', currentValue: 2.1, unit: 'mm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [1.8, 2.0, 2.1], status: 'NORMAL' },
      { id: 's-del-water', name: 'Water Level', parameterKey: 'water_level', currentValue: 1.0, unit: 'm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [0.9, 1.0, 1.0], status: 'NORMAL' },
      { id: 's-del-soil', name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 28.0, unit: '%', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [26, 27, 28], status: 'NORMAL' },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Yamuna floodway baseline steady.',
    whyExplanation: 'Zero upstream reservoir discharge alerts recorded.',
  },
  {
    id: 'loc-dehradun',
    siteId: 'SITE_DDN_15',
    name: 'Dehradun Foothills Slope',
    shortName: 'Dehradun',
    region: 'Uttarakhand',
    latitude: 30.3165,
    longitude: 78.0322,
    disasterType: 'LANDSLIDE',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 15 * 60 * 1000).toISOString(),
    sensors: [
      { id: 's-ddn-rain', name: 'Rainfall', parameterKey: 'rainfall', currentValue: 9.8, unit: 'mm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [7.5, 8.8, 9.8], status: 'NORMAL' },
      { id: 's-ddn-soil', name: 'Soil Moisture', parameterKey: 'soil_moisture', currentValue: 58.0, unit: '%', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [52, 55, 58], status: 'NORMAL' },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Himalayan foothills slope stability nominal.',
    whyExplanation: 'Soil saturation steady with no geotechnical movement.',
  },
  {
    id: 'loc-guwahati',
    siteId: 'SITE_GAU_16',
    name: 'Guwahati Brahmaputra Basin',
    shortName: 'Guwahati',
    region: 'Assam',
    latitude: 26.1445,
    longitude: 91.7362,
    disasterType: 'FLOOD',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 18 * 60 * 1000).toISOString(),
    sensors: [
      { id: 's-gau-rain', name: 'Rainfall', parameterKey: 'rainfall', currentValue: 11.2, unit: 'mm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [9.0, 10.1, 11.2], status: 'NORMAL' },
      { id: 's-gau-water', name: 'Water Level', parameterKey: 'water_level', currentValue: 1.8, unit: 'm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [1.6, 1.7, 1.8], status: 'NORMAL' },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Brahmaputra channel flow operating within standard threshold bounds.',
    whyExplanation: 'Upstream tributaries within safe discharge variance.',
  },
  {
    id: 'loc-chennai',
    siteId: 'SITE_MAA_17',
    name: 'Chennai Adyar Basin',
    shortName: 'Chennai',
    region: 'Tamil Nadu',
    latitude: 13.0827,
    longitude: 80.2707,
    disasterType: 'FLOOD',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 20 * 60 * 1000).toISOString(),
    sensors: [
      { id: 's-maa-rain', name: 'Rainfall', parameterKey: 'rainfall', currentValue: 3.5, unit: 'mm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [3.0, 3.2, 3.5], status: 'NORMAL' },
      { id: 's-maa-water', name: 'Water Level', parameterKey: 'water_level', currentValue: 1.1, unit: 'm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [1.0, 1.1, 1.1], status: 'NORMAL' },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Coastal drainage canals operating normally.',
    whyExplanation: 'Zero anomalous water stages across Adyar and Cooum basins.',
  },
  {
    id: 'loc-hyderabad',
    siteId: 'SITE_HYD_18',
    name: 'Hyderabad Musi Basin',
    shortName: 'Hyderabad',
    region: 'Telangana',
    latitude: 17.385,
    longitude: 78.4867,
    disasterType: 'FLOOD',
    severity: 'NORMAL',
    status: 'NORMAL',
    lastUpdated: new Date(Date.now() - 22 * 60 * 1000).toISOString(),
    sensors: [
      { id: 's-hyd-rain', name: 'Rainfall', parameterKey: 'rainfall', currentValue: 4.1, unit: 'mm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [3.5, 3.8, 4.1], status: 'NORMAL' },
      { id: 's-hyd-water', name: 'Water Level', parameterKey: 'water_level', currentValue: 1.0, unit: 'm', trend: 'STABLE', trendLabel: 'Stable', isAnomaly: false, history: [0.9, 1.0, 1.0], status: 'NORMAL' },
    ],
    affectedSensors: [],
    trend: 'Stable',
    anomalyDetected: false,
    anomalyCount: 0,
    evidenceCoverage: 100,
    explanation: 'Musi river drainage within expected parameters.',
    whyExplanation: 'Normal seasonal variance confirmed across all stations.',
  },
];

/**
 * Maps raw backend state code (S0-S5) to client-friendly severity and label
 */
export function mapBackendStateToClient(state?: StateLevel | null): {
  severity: SeverityLevel;
  status: string;
  trend: 'Rising' | 'Falling' | 'Stable';
} {
  switch (state) {
    case 'S5':
      return { severity: 'CRITICAL', status: 'CRITICAL', trend: 'Rising' };
    case 'S4':
      return { severity: 'CRITICAL', status: 'CRITICAL', trend: 'Rising' };
    case 'S3':
      return { severity: 'WARNING', status: 'WARNING', trend: 'Rising' };
    case 'S2':
      return { severity: 'WARNING', status: 'WARNING', trend: 'Rising' };
    case 'S1':
      return { severity: 'MONITORING', status: 'MONITORING', trend: 'Stable' };
    case 'S0':
    default:
      return { severity: 'NORMAL', status: 'NORMAL', trend: 'Stable' };
  }
}

/**
 * Clean up technical explanation for a non-technical client
 */
export function formatClientExplanation(
  rawRationale?: string | null,
  _disasterType: DisasterType = 'FLOOD',
  severity: SeverityLevel = 'NORMAL'
): string {
  if (!rawRationale) {
    if (severity === 'CRITICAL') {
      return 'Severe anomalous readings across multiple critical hydrological sensors indicate rapid hazard escalation.';
    }
    if (severity === 'WARNING') {
      return 'Rainfall and water-level measurements show rising behavior and multiple anomalous observations.';
    }
    return 'All sensor parameters are operating within historical baseline safety margins.';
  }

  // Strip internal class names or code patterns if present
  let clean = rawRationale
    .replace(/\b(EvidenceSnapshot|AnomalyAssessment|TemporalFeature|StateAssessment|DecisionExplanation|PipelineResult)\b/g, '')
    .replace(/\b(S[0-5])\b/g, (match) => {
      if (match === 'S0') return 'Normal';
      if (match === 'S1') return 'Advisory';
      if (match === 'S2' || match === 'S3') return 'Warning';
      return 'Critical';
    })
    .replace(/\b(RAI|AWE)\b/g, 'Hazard Index')
    .replace(/z-score[s]?\s*[>=<]\s*[\d.]+/gi, 'exceeding normal variance')
    .replace(/\s{2,}/g, ' ')
    .trim();

  if (clean.length < 15) {
    clean = 'Sensor measurements show rising behavior and anomalous observations exceeding historical thresholds.';
  }
  return clean;
}

/**
 * Builds the complete adapted multi-location dataset combining real backend results with regional network
 */
export function adaptLocationsData(
  pipelineResult: PipelineResult | null,
  observations: Observation[] = [],
  selectedDisasterType: DisasterType = 'FLOOD',
  targetLocationId: string = 'loc-bangalore',
  stationOverrides?: Record<string, Partial<MonitoredLocation>>,
  customHistoryEvents?: HistoryEvent[]
): {
  locations: MonitoredLocation[];
  activeEvents: ActiveEvent[];
  summaryStats: SummaryStats;
  disasterSummaries: DisasterCategorySummary[];
  historyEvents: HistoryEvent[];
} {
  // Clone base locations
  const locations: MonitoredLocation[] = BASE_REGIONAL_LOCATIONS.map((loc) => ({
    ...loc,
    sensors: loc.sensors.map((s) => ({ ...s, history: [...s.history] })),
    affectedSensors: [...loc.affectedSensors],
  }));

  // Apply multi-station overrides if present (e.g. from step simulation or custom scenarios)
  if (stationOverrides && Object.keys(stationOverrides).length > 0) {
    Object.entries(stationOverrides).forEach(([id, override]) => {
      const idx = locations.findIndex((l) => l.id === id);
      if (idx !== -1) {
        locations[idx] = {
          ...locations[idx],
          ...override,
          rawResult: override.rawResult !== undefined ? override.rawResult : locations[idx].rawResult,
          sensors: override.sensors ? [...override.sensors] : locations[idx].sensors,
          affectedSensors: override.affectedSensors ? [...override.affectedSensors] : locations[idx].affectedSensors,
        };
      } else {
        locations.push({
          id,
          siteId: override.siteId || `SITE_${id.toUpperCase()}`,
          name: override.name || id,
          shortName: override.shortName || id,
          region: override.region || 'India',
          latitude: override.latitude || 12.97,
          longitude: override.longitude || 77.59,
          disasterType: override.disasterType || 'FLOOD',
          severity: override.severity || 'NORMAL',
          status: override.status || 'NORMAL',
          lastUpdated: override.lastUpdated || new Date().toISOString(),
          sensors: override.sensors || [],
          affectedSensors: override.affectedSensors || [],
          trend: override.trend || 'Stable',
          anomalyDetected: override.anomalyDetected || false,
          anomalyCount: override.anomalyCount || 0,
          evidenceCoverage: 100,
          explanation: override.explanation || '',
          whyExplanation: override.whyExplanation || '',
          rawResult: override.rawResult || null,
        });
      }
    });
  }

  // Update target simulated location with live backend pipeline result ONLY if no local simulation override is active for it
  const hasActiveOverride = Boolean(stationOverrides && stationOverrides[targetLocationId]);
  if (!hasActiveOverride && (pipelineResult || observations.length > 0)) {
    const target = locations.find((l) => l.id === targetLocationId) || locations[0];
    const disaster = pipelineResult?.disaster_type || selectedDisasterType;
    const { severity, status, trend } = mapBackendStateToClient(pipelineResult?.state_assessment?.state);
    
    target.severity = severity;
    target.status = status;
    target.trend = trend;
    target.rawResult = target.rawResult || pipelineResult;
    target.lastUpdated = pipelineResult?.completed_at || new Date().toISOString();
    target.disasterType = disaster;

    const anomalyList = pipelineResult?.anomaly_assessments || [];
    const trippedAnomalies = anomalyList.filter((a) => a.is_anomaly);
    target.anomalyDetected = trippedAnomalies.length > 0;
    target.anomalyCount = trippedAnomalies.length;
    target.evidenceCoverage = pipelineResult?.evidence_snapshot?.coverage_ratio !== undefined
      ? Math.round(pipelineResult.evidence_snapshot.coverage_ratio * 100)
      : 100;

    // Build human-readable explanation
    const cleanExpl = formatClientExplanation(
      pipelineResult?.explanation?.primary_rationale,
      target.disasterType,
      target.severity
    );
    target.explanation = cleanExpl;
    target.whyExplanation = cleanExpl;

    // Dynamically configure sensors based on disaster type if observations are present
    if (observations && observations.length > 0) {
      if (disaster === 'EARTHQUAKE') {
        const accelObs = observations.filter((o) => o.parameter === 'ground_acceleration');
        const vibObs = observations.filter((o) => o.parameter === 'seismic_vibration');
        const dispObs = observations.filter((o) => o.parameter === 'ground_displacement');

        const latestAccel = accelObs[accelObs.length - 1];
        const latestVib = vibObs[vibObs.length - 1];
        const latestDisp = dispObs[dispObs.length - 1];

        target.sensors = [
          {
            id: `s-${target.id}-accel`,
            name: 'Ground Acceleration',
            parameterKey: 'ground_acceleration',
            currentValue: latestAccel?.value ?? 0.05,
            unit: 'g',
            trend: (latestAccel?.value ?? 0) > 0.1 ? 'RISING' : 'STABLE',
            trendLabel: (latestAccel?.value ?? 0) > 0.1 ? 'Rising' : 'Stable',
            isAnomaly: (latestAccel?.value ?? 0) > 0.1,
            history: accelObs.map((o) => o.value).length > 0 ? accelObs.map((o) => o.value) : [0.02, 0.05],
            status: (latestAccel?.value ?? 0) > 0.2 ? 'CRITICAL' : (latestAccel?.value ?? 0) > 0.1 ? 'WARNING' : 'NORMAL',
          },
          {
            id: `s-${target.id}-vib`,
            name: 'Seismic Vibration',
            parameterKey: 'seismic_vibration',
            currentValue: latestVib?.value ?? 0.25,
            unit: 'mm/s',
            trend: (latestVib?.value ?? 0) > 0.5 ? 'RISING' : 'STABLE',
            trendLabel: (latestVib?.value ?? 0) > 0.5 ? 'Rising' : 'Stable',
            isAnomaly: (latestVib?.value ?? 0) > 0.5,
            history: vibObs.map((o) => o.value).length > 0 ? vibObs.map((o) => o.value) : [0.1, 0.25],
            status: (latestVib?.value ?? 0) > 1.0 ? 'CRITICAL' : (latestVib?.value ?? 0) > 0.5 ? 'WARNING' : 'NORMAL',
          },
          {
            id: `s-${target.id}-disp`,
            name: 'Ground Displacement',
            parameterKey: 'ground_displacement',
            currentValue: latestDisp?.value ?? 0.03,
            unit: 'mm',
            trend: (latestDisp?.value ?? 0) > 0.05 ? 'RISING' : 'STABLE',
            trendLabel: (latestDisp?.value ?? 0) > 0.05 ? 'Rising' : 'Stable',
            isAnomaly: (latestDisp?.value ?? 0) > 0.05,
            history: dispObs.map((o) => o.value).length > 0 ? dispObs.map((o) => o.value) : [0.01, 0.03],
            status: (latestDisp?.value ?? 0) > 0.1 ? 'WARNING' : 'NORMAL',
          },
        ];
      } else if (disaster === 'LANDSLIDE') {
        const rainObs = observations.filter((o) => o.parameter === 'rainfall');
        const soilObs = observations.filter((o) => o.parameter === 'soil_moisture');
        const tiltObs = observations.filter((o) => o.parameter === 'ground_tilt');
        const dispObs = observations.filter((o) => o.parameter === 'ground_displacement');

        const latestRain = rainObs[rainObs.length - 1];
        const latestSoil = soilObs[soilObs.length - 1];
        const latestTilt = tiltObs[tiltObs.length - 1];
        const latestDisp = dispObs[dispObs.length - 1];

        target.sensors = [
          {
            id: `s-${target.id}-rain`,
            name: 'Rainfall',
            parameterKey: 'rainfall',
            currentValue: latestRain?.value ?? 25.0,
            unit: 'mm',
            trend: (latestRain?.value ?? 0) > 20 ? 'RISING' : 'STABLE',
            trendLabel: (latestRain?.value ?? 0) > 20 ? 'Rising' : 'Stable',
            isAnomaly: (latestRain?.value ?? 0) > 20,
            history: rainObs.map((o) => o.value).length > 0 ? rainObs.map((o) => o.value) : [10, 18, 25],
            status: (latestRain?.value ?? 0) > 30 ? 'CRITICAL' : (latestRain?.value ?? 0) > 20 ? 'WARNING' : 'NORMAL',
          },
          {
            id: `s-${target.id}-soil`,
            name: 'Soil Moisture',
            parameterKey: 'soil_moisture',
            currentValue: latestSoil?.value ?? 65.0,
            unit: '%',
            trend: (latestSoil?.value ?? 0) > 60 ? 'RISING' : 'STABLE',
            trendLabel: (latestSoil?.value ?? 0) > 60 ? 'Rising' : 'Stable',
            isAnomaly: (latestSoil?.value ?? 0) > 60,
            history: soilObs.map((o) => o.value).length > 0 ? soilObs.map((o) => o.value) : [40, 50, 65],
            status: (latestSoil?.value ?? 0) > 70 ? 'CRITICAL' : (latestSoil?.value ?? 0) > 60 ? 'WARNING' : 'NORMAL',
          },
          {
            id: `s-${target.id}-tilt`,
            name: 'Ground Tilt',
            parameterKey: 'ground_tilt',
            currentValue: latestTilt?.value ?? 2.5,
            unit: 'deg',
            trend: (latestTilt?.value ?? 0) > 2.0 ? 'RISING' : 'STABLE',
            trendLabel: (latestTilt?.value ?? 0) > 2.0 ? 'Rising' : 'Stable',
            isAnomaly: (latestTilt?.value ?? 0) > 2.0,
            history: tiltObs.map((o) => o.value).length > 0 ? tiltObs.map((o) => o.value) : [1.0, 1.5, 2.5],
            status: (latestTilt?.value ?? 0) > 3.0 ? 'CRITICAL' : (latestTilt?.value ?? 0) > 2.0 ? 'WARNING' : 'NORMAL',
          },
          {
            id: `s-${target.id}-disp`,
            name: 'Ground Displacement',
            parameterKey: 'ground_displacement',
            currentValue: latestDisp?.value ?? 1.4,
            unit: 'mm',
            trend: (latestDisp?.value ?? 0) > 1.0 ? 'RISING' : 'STABLE',
            trendLabel: (latestDisp?.value ?? 0) > 1.0 ? 'Rising' : 'Stable',
            isAnomaly: (latestDisp?.value ?? 0) > 1.0,
            history: dispObs.map((o) => o.value).length > 0 ? dispObs.map((o) => o.value) : [0.5, 0.8, 1.4],
            status: (latestDisp?.value ?? 0) > 2.0 ? 'CRITICAL' : (latestDisp?.value ?? 0) > 1.0 ? 'WARNING' : 'NORMAL',
          },
        ];
      } else {
        // Flood parameters
        const rainObs = observations.filter((o) => o.parameter === 'rainfall');
        const waterObs = observations.filter((o) => o.parameter === 'water_level');
        const soilObs = observations.filter((o) => o.parameter === 'soil_moisture');

        const latestRain = rainObs[rainObs.length - 1];
        const latestWater = waterObs[waterObs.length - 1];
        const latestSoil = soilObs[soilObs.length - 1];

        target.sensors = [
          {
            id: `s-${target.id}-rain`,
            name: 'Rainfall',
            parameterKey: 'rainfall',
            currentValue: latestRain?.value ?? 25.0,
            unit: 'mm',
            trend: (latestRain?.value ?? 0) > 20 ? 'RISING' : 'STABLE',
            trendLabel: (latestRain?.value ?? 0) > 20 ? 'Rising' : 'Stable',
            isAnomaly: (latestRain?.value ?? 0) > 20,
            history: rainObs.map((o) => o.value).length > 0 ? rainObs.map((o) => o.value) : [10, 15, 25],
            status: (latestRain?.value ?? 0) > 30 ? 'CRITICAL' : (latestRain?.value ?? 0) > 20 ? 'WARNING' : 'NORMAL',
          },
          {
            id: `s-${target.id}-water`,
            name: 'Water Level',
            parameterKey: 'water_level',
            currentValue: latestWater?.value ?? 2.8,
            unit: 'm',
            trend: (latestWater?.value ?? 0) > 2.4 ? 'RISING' : 'STABLE',
            trendLabel: (latestWater?.value ?? 0) > 2.4 ? 'Rising' : 'Stable',
            isAnomaly: (latestWater?.value ?? 0) > 2.4,
            history: waterObs.map((o) => o.value).length > 0 ? waterObs.map((o) => o.value) : [2.0, 2.3, 2.8],
            status: (latestWater?.value ?? 0) > 3.0 ? 'CRITICAL' : (latestWater?.value ?? 0) > 2.4 ? 'WARNING' : 'NORMAL',
          },
          {
            id: `s-${target.id}-soil`,
            name: 'Soil Moisture',
            parameterKey: 'soil_moisture',
            currentValue: latestSoil?.value ?? 55.0,
            unit: '%',
            trend: (latestSoil?.value ?? 0) > 50 ? 'RISING' : 'STABLE',
            trendLabel: (latestSoil?.value ?? 0) > 50 ? 'Rising' : 'Stable',
            isAnomaly: (latestSoil?.value ?? 0) > 50,
            history: soilObs.map((o) => o.value).length > 0 ? soilObs.map((o) => o.value) : [40, 45, 55],
            status: (latestSoil?.value ?? 0) > 65 ? 'CRITICAL' : (latestSoil?.value ?? 0) > 50 ? 'WARNING' : 'NORMAL',
          },
        ];
      }
    }

    // Determine affected sensors
    target.affectedSensors = target.sensors
      .filter((s) => s.isAnomaly || s.trend === 'RISING')
      .map((s) => s.name);
    if (target.affectedSensors.length === 0 && (target.severity === 'WARNING' || target.severity === 'CRITICAL')) {
      target.affectedSensors = target.sensors.slice(0, 2).map((s) => s.name);
    }
  }

  // Ensure every location has a valid, schema-compliant rawResult for developer inspection
  locations.forEach((loc) => {
    if (!loc.rawResult) {
      loc.rawResult = buildPipelineResultForLocation(loc);
    }
  });

  // Derive Summary Stats
  const criticalCount = locations.filter((l) => l.severity === 'CRITICAL').length;
  const warningCount = locations.filter((l) => l.severity === 'WARNING').length;
  const normalCount = locations.filter((l) => l.severity === 'NORMAL' || l.severity === 'MONITORING').length;
  const activeEventsCount = criticalCount + warningCount;

  const summaryStats: SummaryStats = {
    monitoredLocations: locations.length,
    activeEvents: activeEventsCount,
    normalLocations: normalCount,
    warningLocations: warningCount,
    criticalLocations: criticalCount,
  };

  // Build Active Events Panel List
  const activeEvents: ActiveEvent[] = locations
    .filter((l) => l.severity === 'CRITICAL' || l.severity === 'WARNING')
    .map((l) => ({
      id: `event-${l.id}`,
      locationId: l.id,
      locationName: l.shortName,
      disasterType: l.disasterType,
      severity: l.severity,
      status: l.status,
      affectedSensors: l.sensors
        .filter((s) => l.affectedSensors.includes(s.name) || s.isAnomaly)
        .map((s) => ({
          name: s.name,
          trend: s.trend,
          value: `${s.currentValue} ${s.unit}`,
        })),
      updatedAt: formatRelativeTime(l.lastUpdated),
      summary: l.explanation,
    }));

  // Build Disaster Categories Overview
  const floodLocs = locations.filter((l) => l.disasterType === 'FLOOD');
  const landslideLocs = locations.filter((l) => l.disasterType === 'LANDSLIDE');
  const earthquakeLocs = locations.filter((l) => l.disasterType === 'EARTHQUAKE');

  const disasterSummaries: DisasterCategorySummary[] = [
    {
      type: 'FLOOD',
      name: 'Flood',
      icon: '🌧️',
      activeLocations: floodLocs.length,
      criticalCount: floodLocs.filter((l) => l.severity === 'CRITICAL').length,
      warningCount: floodLocs.filter((l) => l.severity === 'WARNING').length,
      normalCount: floodLocs.filter((l) => l.severity === 'NORMAL' || l.severity === 'MONITORING').length,
      isSupported: true,
      statusMessage: 'Active Analytical Engine',
      description: 'Precipitation, reservoir surge & riverine stage monitoring.',
    },
    {
      type: 'LANDSLIDE',
      name: 'Landslide',
      icon: '⛰️',
      activeLocations: landslideLocs.length,
      criticalCount: landslideLocs.filter((l) => l.severity === 'CRITICAL').length,
      warningCount: landslideLocs.filter((l) => l.severity === 'WARNING').length,
      normalCount: landslideLocs.filter((l) => l.severity === 'NORMAL' || l.severity === 'MONITORING').length,
      isSupported: true,
      statusMessage: 'Prototype Scenario Simulation',
      description: 'Slope precipitation, soil saturation & ground tilt tracking.',
    },
    {
      type: 'EARTHQUAKE',
      name: 'Earthquake',
      icon: '🌎',
      activeLocations: earthquakeLocs.length,
      criticalCount: 0,
      warningCount: 0,
      normalCount: 0,
      isSupported: false,
      statusMessage: 'Prototype monitoring not active',
      description: 'Experimental seismic motion tracking. Not active for operational warning.',
    },
  ];

  // Build History Records (Dynamic from simulation or initial baseline verification)
  const historyEvents: HistoryEvent[] = customHistoryEvents && customHistoryEvents.length > 0
    ? customHistoryEvents
    : [
        {
          id: 'h-init-1',
          time: formatTimeOfDay(new Date(Date.now() - 5 * 60 * 1000)),
          timestamp: new Date(Date.now() - 5 * 60 * 1000).toISOString(),
          location: 'Network Mesh',
          locationId: 'loc-bangalore',
          event: 'Network Calibration',
          disasterType: 'FLOOD',
          status: 'Normal',
          severity: 'NORMAL',
          trend: 'Stable',
          description: 'All 12 regional monitoring stations online; zero threshold breaches detected.',
        },
        {
          id: 'h-init-2',
          time: formatTimeOfDay(new Date(Date.now() - 15 * 60 * 1000)),
          timestamp: new Date(Date.now() - 15 * 60 * 1000).toISOString(),
          location: 'Western Ghats',
          locationId: 'loc-wayanad',
          event: 'Baseline Verification',
          disasterType: 'LANDSLIDE',
          status: 'Normal',
          severity: 'NORMAL',
          trend: 'Stable',
          description: 'Slope inclinometers and soil moisture sensors calibrated within nominal margins.',
        },
      ];

  return {
    locations,
    activeEvents,
    summaryStats,
    disasterSummaries,
    historyEvents,
  };
}
