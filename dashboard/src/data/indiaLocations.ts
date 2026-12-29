export interface LocationItem {
  id: string;
  name: string;
  state: string;
  stateCode: string;
  district?: string;
  type: 'city' | 'district' | 'state';
  latitude: number;
  longitude: number;
  siteId: string;
  risk: 'SAFE' | 'WATCH' | 'WARNING' | 'CRITICAL';
  statusText: string;
  disasterType: 'FLOOD' | 'LANDSLIDE' | 'EARTHQUAKE';
  rainfall: number;
  waterLevel: number;
  soilMoisture: number;
  groundAcceleration?: number;
  seismicVibration?: number;
  activeAlertsCount: number;
}

export interface StateGeoInfo {
  code: string;
  name: string;
  capital: string;
  region: 'North' | 'South' | 'East' | 'West' | 'Central' | 'Northeast' | 'UT';
  risk: 'SAFE' | 'WATCH' | 'WARNING' | 'CRITICAL';
  center: [number, number]; // [lat, lng]
  districtsCount: number;
  keyDistricts: string[];
  pathData?: string;
}

export const INDIAN_STATES: StateGeoInfo[] = [
  { code: 'AP', name: 'Andhra Pradesh', capital: 'Amaravati', region: 'South', risk: 'SAFE', center: [15.9129, 79.7400], districtsCount: 26, keyDistricts: ['Visakhapatnam', 'Vijayawada', 'Guntur', 'Tirupati'] },
  { code: 'AR', name: 'Arunachal Pradesh', capital: 'Itanagar', region: 'Northeast', risk: 'WATCH', center: [28.2180, 94.7278], districtsCount: 25, keyDistricts: ['Itanagar', 'Tawang', 'Pasighat'] },
  { code: 'AS', name: 'Assam', capital: 'Dispur', region: 'Northeast', risk: 'WATCH', center: [26.2006, 92.9376], districtsCount: 35, keyDistricts: ['Guwahati', 'Dibrugarh', 'Silchar', 'Jorhat'] },
  { code: 'BR', name: 'Bihar', capital: 'Patna', region: 'East', risk: 'SAFE', center: [25.0961, 85.3131], districtsCount: 38, keyDistricts: ['Patna', 'Gaya', 'Bhagalpur', 'Muzaffarpur'] },
  { code: 'CG', name: 'Chhattisgarh', capital: 'Raipur', region: 'Central', risk: 'SAFE', center: [21.2787, 81.8661], districtsCount: 33, keyDistricts: ['Raipur', 'Bhilai', 'Bilaspur'] },
  { code: 'GA', name: 'Goa', capital: 'Panaji', region: 'West', risk: 'SAFE', center: [15.2993, 74.1240], districtsCount: 2, keyDistricts: ['North Goa', 'South Goa', 'Panaji', 'Margao'] },
  { code: 'GJ', name: 'Gujarat', capital: 'Gandhinagar', region: 'West', risk: 'SAFE', center: [22.2587, 71.1924], districtsCount: 33, keyDistricts: ['Ahmedabad', 'Surat', 'Vadodara', 'Rajkot', 'Kutch'] },
  { code: 'HR', name: 'Haryana', capital: 'Chandigarh', region: 'North', risk: 'SAFE', center: [29.0588, 76.0856], districtsCount: 22, keyDistricts: ['Gurugram', 'Faridabad', 'Panipat', 'Ambala'] },
  { code: 'HP', name: 'Himachal Pradesh', capital: 'Shimla', region: 'North', risk: 'WATCH', center: [31.1048, 77.1734], districtsCount: 12, keyDistricts: ['Shimla', 'Manali', 'Kullu', 'Dharamshala'] },
  { code: 'JH', name: 'Jharkhand', capital: 'Ranchi', region: 'East', risk: 'SAFE', center: [23.6102, 85.2799], districtsCount: 24, keyDistricts: ['Ranchi', 'Jamshedpur', 'Dhanbad'] },
  { code: 'KA', name: 'Karnataka', capital: 'Bengaluru', region: 'South', risk: 'SAFE', center: [15.3173, 75.7139], districtsCount: 31, keyDistricts: ['Mysuru', 'Bengaluru', 'Kodagu', 'Mangaluru', 'Shivamogga', 'Hassan', 'Belagavi', 'Tumakuru'] },
  { code: 'KL', name: 'Kerala', capital: 'Thiruvananthapuram', region: 'South', risk: 'WATCH', center: [10.8505, 76.2711], districtsCount: 14, keyDistricts: ['Wayanad', 'Kochi', 'Kozhikode', 'Idukki', 'Alappuzha'] },
  { code: 'MP', name: 'Madhya Pradesh', capital: 'Bhopal', region: 'Central', risk: 'SAFE', center: [22.9734, 78.6569], districtsCount: 55, keyDistricts: ['Bhopal', 'Indore', 'Jabalpur', 'Gwalior'] },
  { code: 'MH', name: 'Maharashtra', capital: 'Mumbai', region: 'West', risk: 'SAFE', center: [19.7515, 75.7139], districtsCount: 36, keyDistricts: ['Mumbai', 'Pune', 'Nagpur', 'Nashik', 'Kolhapur'] },
  { code: 'MN', name: 'Manipur', capital: 'Imphal', region: 'Northeast', risk: 'SAFE', center: [24.6637, 93.9063], districtsCount: 16, keyDistricts: ['Imphal', 'Churachandpur'] },
  { code: 'ML', name: 'Meghalaya', capital: 'Shillong', region: 'Northeast', risk: 'SAFE', center: [25.4670, 91.3662], districtsCount: 12, keyDistricts: ['Shillong', 'Cherrapunji', 'Tura'] },
  { code: 'MZ', name: 'Mizoram', capital: 'Aizawl', region: 'Northeast', risk: 'SAFE', center: [23.1645, 92.9376], districtsCount: 11, keyDistricts: ['Aizawl', 'Lunglei'] },
  { code: 'NL', name: 'Nagaland', capital: 'Kohima', region: 'Northeast', risk: 'SAFE', center: [26.1584, 94.5624], districtsCount: 16, keyDistricts: ['Kohima', 'Dimapur'] },
  { code: 'OD', name: 'Odisha', capital: 'Bhubaneswar', region: 'East', risk: 'SAFE', center: [20.9517, 85.0985], districtsCount: 30, keyDistricts: ['Bhubaneswar', 'Cuttack', 'Puri', 'Balasore'] },
  { code: 'PB', name: 'Punjab', capital: 'Chandigarh', region: 'North', risk: 'SAFE', center: [31.1471, 75.3412], districtsCount: 23, keyDistricts: ['Amritsar', 'Ludhiana', 'Jalandhar', 'Patiala'] },
  { code: 'RJ', name: 'Rajasthan', capital: 'Jaipur', region: 'West', risk: 'SAFE', center: [27.0238, 74.2179], districtsCount: 50, keyDistricts: ['Jaipur', 'Jodhpur', 'Udaipur', 'Kota', 'Bikaner'] },
  { code: 'SK', name: 'Sikkim', capital: 'Gangtok', region: 'Northeast', risk: 'SAFE', center: [27.5330, 88.5122], districtsCount: 6, keyDistricts: ['Gangtok', 'Namchi', 'Mangan'] },
  { code: 'TN', name: 'Tamil Nadu', capital: 'Chennai', region: 'South', risk: 'SAFE', center: [11.1271, 78.6569], districtsCount: 38, keyDistricts: ['Chennai', 'Coimbatore', 'Madurai', 'Nilgiris (Ooty)', 'Salem'] },
  { code: 'TS', name: 'Telangana', capital: 'Hyderabad', region: 'South', risk: 'SAFE', center: [18.1124, 79.0193], districtsCount: 33, keyDistricts: ['Hyderabad', 'Warangal', 'Nizamabad'] },
  { code: 'TR', name: 'Tripura', capital: 'Agartala', region: 'Northeast', risk: 'SAFE', center: [23.9408, 91.9882], districtsCount: 8, keyDistricts: ['Agartala', 'Udaipur'] },
  { code: 'UP', name: 'Uttar Pradesh', capital: 'Lucknow', region: 'North', risk: 'SAFE', center: [26.8467, 80.9462], districtsCount: 75, keyDistricts: ['Lucknow', 'Varanasi', 'Kanpur', 'Agra', 'Prayagraj'] },
  { code: 'UK', name: 'Uttarakhand', capital: 'Dehradun', region: 'North', risk: 'WATCH', center: [30.0668, 79.0193], districtsCount: 13, keyDistricts: ['Dehradun', 'Nainital', 'Haridwar', 'Rishikesh', 'Chamoli'] },
  { code: 'WB', name: 'West Bengal', capital: 'Kolkata', region: 'East', risk: 'SAFE', center: [22.9868, 87.8550], districtsCount: 23, keyDistricts: ['Kolkata', 'Darjeeling', 'Howrah', 'Siliguri'] },
  // Union Territories
  { code: 'DL', name: 'Delhi', capital: 'New Delhi', region: 'UT', risk: 'SAFE', center: [28.7041, 77.1025], districtsCount: 11, keyDistricts: ['New Delhi', 'North Delhi', 'South Delhi', 'Central Delhi'] },
  { code: 'JK', name: 'Jammu & Kashmir', capital: 'Srinagar', region: 'UT', risk: 'SAFE', center: [33.7782, 76.5762], districtsCount: 20, keyDistricts: ['Srinagar', 'Jammu', 'Anantnag', 'Baramulla'] },
  { code: 'LA', name: 'Ladakh', capital: 'Leh', region: 'UT', risk: 'SAFE', center: [34.1526, 77.5771], districtsCount: 2, keyDistricts: ['Leh', 'Kargil'] },
  { code: 'CH', name: 'Chandigarh', capital: 'Chandigarh', region: 'UT', risk: 'SAFE', center: [30.7333, 76.7794], districtsCount: 1, keyDistricts: ['Chandigarh'] },
  { code: 'PY', name: 'Puducherry', capital: 'Puducherry', region: 'UT', risk: 'SAFE', center: [11.9416, 79.8083], districtsCount: 4, keyDistricts: ['Puducherry', 'Karaikal', 'Mahe'] },
  { code: 'AN', name: 'Andaman & Nicobar', capital: 'Port Blair', region: 'UT', risk: 'SAFE', center: [11.7401, 92.6586], districtsCount: 3, keyDistricts: ['Port Blair', 'Nicobar'] },
  { code: 'LD', name: 'Lakshadweep', capital: 'Kavaratti', region: 'UT', risk: 'SAFE', center: [10.5667, 72.6417], districtsCount: 1, keyDistricts: ['Kavaratti'] },
  { code: 'DN', name: 'Dadra & Nagar Haveli', capital: 'Daman', region: 'UT', risk: 'SAFE', center: [20.4283, 72.8397], districtsCount: 3, keyDistricts: ['Daman', 'Diu', 'Silvassa'] },
];

export const PRIMARY_MONITORED_LOCATIONS: LocationItem[] = [
  {
    id: 'loc-mysore',
    name: 'Mysuru',
    state: 'Karnataka',
    stateCode: 'KA',
    district: 'Mysuru',
    type: 'city',
    latitude: 12.2958,
    longitude: 76.6394,
    siteId: 'SITE_MYS_02',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'FLOOD',
    rainfall: 4.8,
    waterLevel: 1.2,
    soilMoisture: 41.0,
    groundAcceleration: 0.02,
    seismicVibration: 0.15,
    activeAlertsCount: 0,
  },
  {
    id: 'loc-bangalore',
    name: 'Bengaluru',
    state: 'Karnataka',
    stateCode: 'KA',
    district: 'Bengaluru Urban',
    type: 'city',
    latitude: 12.9716,
    longitude: 77.5946,
    siteId: 'site-01',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'FLOOD',
    rainfall: 5.5,
    waterLevel: 1.2,
    soilMoisture: 36.0,
    groundAcceleration: 0.01,
    seismicVibration: 0.12,
    activeAlertsCount: 0,
  },
  {
    id: 'loc-coorg',
    name: 'Kodagu (Coorg)',
    state: 'Karnataka',
    stateCode: 'KA',
    district: 'Kodagu',
    type: 'district',
    latitude: 12.4244,
    longitude: 75.7382,
    siteId: 'SITE_CRG_06',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'LANDSLIDE',
    rainfall: 8.2,
    waterLevel: 1.4,
    soilMoisture: 46.0,
    activeAlertsCount: 0,
  },
  {
    id: 'loc-wayanad',
    name: 'Wayanad',
    state: 'Kerala',
    stateCode: 'KL',
    district: 'Wayanad',
    type: 'district',
    latitude: 11.6854,
    longitude: 76.1320,
    siteId: 'SITE_WYD_03',
    risk: 'WATCH',
    statusText: 'Moderate risk',
    disasterType: 'LANDSLIDE',
    rainfall: 12.4,
    waterLevel: 1.6,
    soilMoisture: 64.0,
    groundAcceleration: 0.04,
    activeAlertsCount: 1,
  },
  {
    id: 'loc-mangalore',
    name: 'Mangaluru',
    state: 'Karnataka',
    stateCode: 'KA',
    district: 'Dakshina Kannada',
    type: 'city',
    latitude: 12.9141,
    longitude: 74.8560,
    siteId: 'SITE_MNG_04',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'FLOOD',
    rainfall: 7.5,
    waterLevel: 1.3,
    soilMoisture: 42.0,
    activeAlertsCount: 0,
  },
  {
    id: 'loc-tumkur',
    name: 'Tumakuru',
    state: 'Karnataka',
    stateCode: 'KA',
    district: 'Tumakuru',
    type: 'city',
    latitude: 13.3379,
    longitude: 77.1173,
    siteId: 'SITE_TMK_05',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'FLOOD',
    rainfall: 4.5,
    waterLevel: 1.2,
    soilMoisture: 38.0,
    activeAlertsCount: 0,
  },
  {
    id: 'loc-shimoga',
    name: 'Shivamogga',
    state: 'Karnataka',
    stateCode: 'KA',
    district: 'Shivamogga',
    type: 'city',
    latitude: 13.9299,
    longitude: 75.5681,
    siteId: 'SITE_SMG_07',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'FLOOD',
    rainfall: 3.1,
    waterLevel: 1.4,
    soilMoisture: 35.0,
    activeAlertsCount: 0,
  },
  {
    id: 'loc-hassan',
    name: 'Hassan',
    state: 'Karnataka',
    stateCode: 'KA',
    district: 'Hassan',
    type: 'city',
    latitude: 13.0033,
    longitude: 76.1004,
    siteId: 'SITE_HSN_08',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'FLOOD',
    rainfall: 5.1,
    waterLevel: 1.1,
    soilMoisture: 39.0,
    activeAlertsCount: 0,
  },
  {
    id: 'loc-ooty',
    name: 'Nilgiris (Ooty)',
    state: 'Tamil Nadu',
    stateCode: 'TN',
    district: 'Nilgiris',
    type: 'city',
    latitude: 11.4102,
    longitude: 76.6950,
    siteId: 'SITE_OTY_09',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'LANDSLIDE',
    rainfall: 5.0,
    waterLevel: 1.0,
    soilMoisture: 45.0,
    activeAlertsCount: 0,
  },
  {
    id: 'loc-belgaum',
    name: 'Belagavi',
    state: 'Karnataka',
    stateCode: 'KA',
    district: 'Belagavi',
    type: 'city',
    latitude: 15.8497,
    longitude: 74.4977,
    siteId: 'SITE_BLG_10',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'FLOOD',
    rainfall: 4.2,
    waterLevel: 1.3,
    soilMoisture: 37.0,
    activeAlertsCount: 0,
  },
  {
    id: 'loc-chikmagalur',
    name: 'Chikkamagaluru',
    state: 'Karnataka',
    stateCode: 'KA',
    district: 'Chikkamagaluru',
    type: 'city',
    latitude: 13.3161,
    longitude: 75.7720,
    siteId: 'SITE_CKM_12',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'FLOOD',
    rainfall: 7.2,
    waterLevel: 1.3,
    soilMoisture: 40.0,
    activeAlertsCount: 0,
  },
  // Key National Hubs
  {
    id: 'loc-mumbai',
    name: 'Mumbai',
    state: 'Maharashtra',
    stateCode: 'MH',
    district: 'Mumbai Suburban',
    type: 'city',
    latitude: 19.0760,
    longitude: 72.8777,
    siteId: 'site-mum-01',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'FLOOD',
    rainfall: 6.0,
    waterLevel: 1.2,
    soilMoisture: 44.0,
    activeAlertsCount: 0,
  },
  {
    id: 'loc-delhi',
    name: 'New Delhi',
    state: 'Delhi',
    stateCode: 'DL',
    district: 'New Delhi',
    type: 'city',
    latitude: 28.6139,
    longitude: 77.2090,
    siteId: 'site-del-01',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'FLOOD',
    rainfall: 2.1,
    waterLevel: 1.0,
    soilMoisture: 28.0,
    activeAlertsCount: 0,
  },
  {
    id: 'loc-dehradun',
    name: 'Dehradun',
    state: 'Uttarakhand',
    stateCode: 'UK',
    district: 'Dehradun',
    type: 'city',
    latitude: 30.3165,
    longitude: 78.0322,
    siteId: 'site-ddn-01',
    risk: 'WATCH',
    statusText: 'Moderate risk',
    disasterType: 'LANDSLIDE',
    rainfall: 9.8,
    waterLevel: 1.5,
    soilMoisture: 58.0,
    activeAlertsCount: 0,
  },
  {
    id: 'loc-guwahati',
    name: 'Guwahati',
    state: 'Assam',
    stateCode: 'AS',
    district: 'Kamrup Metropolitan',
    type: 'city',
    latitude: 26.1445,
    longitude: 91.7362,
    siteId: 'site-gau-01',
    risk: 'WATCH',
    statusText: 'Moderate risk',
    disasterType: 'FLOOD',
    rainfall: 11.2,
    waterLevel: 1.8,
    soilMoisture: 61.0,
    activeAlertsCount: 1,
  },
  {
    id: 'loc-chennai',
    name: 'Chennai',
    state: 'Tamil Nadu',
    stateCode: 'TN',
    district: 'Chennai',
    type: 'city',
    latitude: 13.0827,
    longitude: 80.2707,
    siteId: 'site-maa-01',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'FLOOD',
    rainfall: 3.5,
    waterLevel: 1.1,
    soilMoisture: 33.0,
    activeAlertsCount: 0,
  },
  {
    id: 'loc-hyderabad',
    name: 'Hyderabad',
    state: 'Telangana',
    stateCode: 'TS',
    district: 'Hyderabad',
    type: 'city',
    latitude: 17.3850,
    longitude: 78.4867,
    siteId: 'site-hyd-01',
    risk: 'SAFE',
    statusText: 'Low risk',
    disasterType: 'FLOOD',
    rainfall: 4.1,
    waterLevel: 1.0,
    soilMoisture: 30.0,
    activeAlertsCount: 0,
  },
];

/**
 * Clean search autocomplete logic
 */
export function searchLocations(query: string): Array<{
  id: string;
  label: string;
  sublabel: string;
  type: 'city' | 'district' | 'state';
  stateCode: string;
  risk: 'SAFE' | 'WATCH' | 'WARNING' | 'CRITICAL';
}> {
  const q = query.trim().toLowerCase();
  if (!q) return [];

  const results: Array<{
    id: string;
    label: string;
    sublabel: string;
    type: 'city' | 'district' | 'state';
    stateCode: string;
    risk: 'SAFE' | 'WATCH' | 'WARNING' | 'CRITICAL';
    score: number;
  }> = [];

  // Match cities / districts
  for (const loc of PRIMARY_MONITORED_LOCATIONS) {
    const nameMatch = loc.name.toLowerCase().includes(q);
    const districtMatch = loc.district?.toLowerCase().includes(q);
    const stateMatch = loc.state.toLowerCase().includes(q);

    if (nameMatch || districtMatch || stateMatch) {
      let score = 0;
      if (loc.name.toLowerCase().startsWith(q)) score += 10;
      else if (nameMatch) score += 5;
      if (loc.district?.toLowerCase().startsWith(q)) score += 4;
      if (loc.state.toLowerCase().startsWith(q)) score += 2;

      results.push({
        id: loc.id,
        label: loc.name,
        sublabel: `${loc.district ? loc.district + ', ' : ''}${loc.state}`,
        type: loc.type,
        stateCode: loc.stateCode,
        risk: loc.risk,
        score,
      });
    }
  }

  // Match states
  for (const st of INDIAN_STATES) {
    if (st.name.toLowerCase().includes(q) || st.code.toLowerCase() === q) {
      const score = st.name.toLowerCase().startsWith(q) ? 8 : 4;
      results.push({
        id: `state-${st.code.toLowerCase()}`,
        label: st.name,
        sublabel: `State (${st.districtsCount} Districts)`,
        type: 'state',
        stateCode: st.code,
        risk: st.risk,
        score,
      });
    }
  }

  // Sort by relevance score
  return results.sort((a, b) => b.score - a.score).slice(0, 7);
}

/**
 * Resolves a state code into its primary monitored location
 */
export function getPrimaryLocationForState(stateCode: string): LocationItem {
  const match = PRIMARY_MONITORED_LOCATIONS.find((l) => l.stateCode === stateCode);
  if (match) return match;

  const state = INDIAN_STATES.find((s) => s.code === stateCode);
  const fallbackName = state ? state.name : 'Mysuru';

  return {
    id: `loc-${(state?.code || 'mys').toLowerCase()}`,
    name: state ? state.capital : 'Mysuru',
    state: fallbackName,
    stateCode: stateCode,
    type: 'state',
    latitude: state?.center[0] || 12.2958,
    longitude: state?.center[1] || 76.6394,
    siteId: 'SITE_MYS_02',
    risk: state?.risk || 'SAFE',
    statusText: 'Low risk',
    disasterType: 'FLOOD',
    rainfall: 4.8,
    waterLevel: 1.2,
    soilMoisture: 40.0,
    activeAlertsCount: 0,
  };
}

export interface DistrictItem {
  id: string;
  name: string;
  stateCode: string;
  stateName: string;
  risk: 'SAFE' | 'WATCH' | 'WARNING' | 'CRITICAL';
  statusText: string;
  disasterType: 'FLOOD' | 'LANDSLIDE' | 'EARTHQUAKE';
  rainfall: number;
  waterLevel: number;
  soilMoisture: number;
  activeAlertsCount: number;
  latitude: number;
  longitude: number;
  isMonitoredHub?: boolean;
}

// Comprehensive catalog of districts for interactive drilldown inside the 3D map
const STATE_DISTRICTS_MAP: Record<string, Array<Omit<DistrictItem, 'stateCode' | 'stateName'>>> = {
  KA: [
    { id: 'ka-mys', name: 'Mysuru', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.8, waterLevel: 1.2, soilMoisture: 41, activeAlertsCount: 0, latitude: 12.2958, longitude: 76.6394, isMonitoredHub: true },
    { id: 'ka-blr-u', name: 'Bengaluru Urban', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 5.5, waterLevel: 1.2, soilMoisture: 36, activeAlertsCount: 0, latitude: 12.9716, longitude: 77.5946, isMonitoredHub: true },
    { id: 'ka-crg', name: 'Kodagu (Coorg)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'LANDSLIDE', rainfall: 8.2, waterLevel: 1.4, soilMoisture: 46, activeAlertsCount: 0, latitude: 12.4244, longitude: 75.7382, isMonitoredHub: true },
    { id: 'ka-mng', name: 'Dakshina Kannada (Mangaluru)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 7.5, waterLevel: 1.3, soilMoisture: 42, activeAlertsCount: 0, latitude: 12.9141, longitude: 74.8560, isMonitoredHub: true },
    { id: 'ka-smg', name: 'Shivamogga', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.1, waterLevel: 1.4, soilMoisture: 35, activeAlertsCount: 0, latitude: 13.9299, longitude: 75.5681, isMonitoredHub: true },
    { id: 'ka-hsn', name: 'Hassan', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 5.1, waterLevel: 1.1, soilMoisture: 39, activeAlertsCount: 0, latitude: 13.0033, longitude: 76.1004, isMonitoredHub: true },
    { id: 'ka-blg', name: 'Belagavi', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.2, waterLevel: 1.3, soilMoisture: 37, activeAlertsCount: 0, latitude: 15.8497, longitude: 74.4977, isMonitoredHub: true },
    { id: 'ka-ckm', name: 'Chikkamagaluru', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'LANDSLIDE', rainfall: 7.2, waterLevel: 1.3, soilMoisture: 40, activeAlertsCount: 0, latitude: 13.3161, longitude: 75.7720, isMonitoredHub: true },
    { id: 'ka-tmk', name: 'Tumakuru', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.5, waterLevel: 1.2, soilMoisture: 38, activeAlertsCount: 0, latitude: 13.3379, longitude: 77.1173, isMonitoredHub: true },
    { id: 'ka-udp', name: 'Udupi', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 6.8, waterLevel: 1.2, soilMoisture: 44, activeAlertsCount: 0, latitude: 13.3409, longitude: 74.7421 },
    { id: 'ka-ukn', name: 'Uttara Kannada (Karwar)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'LANDSLIDE', rainfall: 8.1, waterLevel: 1.4, soilMoisture: 48, activeAlertsCount: 0, latitude: 14.8185, longitude: 74.1303 },
    { id: 'ka-mnd', name: 'Mandya', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.0, waterLevel: 1.2, soilMoisture: 36, activeAlertsCount: 0, latitude: 12.5242, longitude: 76.8958 },
    { id: 'ka-cmr', name: 'Chamarajanagar', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.8, waterLevel: 1.1, soilMoisture: 34, activeAlertsCount: 0, latitude: 11.9261, longitude: 76.9437 },
    { id: 'ka-dvg', name: 'Davanagere', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.2, waterLevel: 1.0, soilMoisture: 32, activeAlertsCount: 0, latitude: 14.4644, longitude: 75.9218 },
    { id: 'ka-blr-r', name: 'Bengaluru Rural', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.9, waterLevel: 1.1, soilMoisture: 35, activeAlertsCount: 0, latitude: 13.2307, longitude: 77.5518 },
    { id: 'ka-dwd', name: 'Dharwad', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.9, waterLevel: 1.1, soilMoisture: 33, activeAlertsCount: 0, latitude: 15.4589, longitude: 75.0078 },
    { id: 'ka-blr-b', name: 'Ballari', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 2.8, waterLevel: 0.9, soilMoisture: 28, activeAlertsCount: 0, latitude: 15.1394, longitude: 76.9214 },
    { id: 'ka-vjy', name: 'Vijayapura', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 2.5, waterLevel: 0.9, soilMoisture: 26, activeAlertsCount: 0, latitude: 16.8302, longitude: 75.7100 },
  ],
  MH: [
    { id: 'mh-mum-s', name: 'Mumbai Suburban', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 6.0, waterLevel: 1.2, soilMoisture: 44, activeAlertsCount: 0, latitude: 19.0760, longitude: 72.8777, isMonitoredHub: true },
    { id: 'mh-mum-c', name: 'Mumbai City', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 5.8, waterLevel: 1.2, soilMoisture: 42, activeAlertsCount: 0, latitude: 18.9388, longitude: 72.8354 },
    { id: 'mh-pune', name: 'Pune', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.8, waterLevel: 1.1, soilMoisture: 38, activeAlertsCount: 0, latitude: 18.5204, longitude: 73.8567 },
    { id: 'mh-thn', name: 'Thane', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 6.2, waterLevel: 1.3, soilMoisture: 45, activeAlertsCount: 0, latitude: 19.2183, longitude: 72.9781 },
    { id: 'mh-rgd', name: 'Raigad', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'LANDSLIDE', rainfall: 7.5, waterLevel: 1.3, soilMoisture: 47, activeAlertsCount: 0, latitude: 18.5158, longitude: 73.1812 },
    { id: 'mh-rtn', name: 'Ratnagiri', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 8.0, waterLevel: 1.4, soilMoisture: 49, activeAlertsCount: 0, latitude: 16.9902, longitude: 73.3120 },
    { id: 'mh-klh', name: 'Kolhapur', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 5.4, waterLevel: 1.2, soilMoisture: 41, activeAlertsCount: 0, latitude: 16.7050, longitude: 74.2433 },
    { id: 'mh-nsk', name: 'Nashik', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.2, waterLevel: 1.0, soilMoisture: 36, activeAlertsCount: 0, latitude: 19.9975, longitude: 73.7898 },
    { id: 'mh-ngp', name: 'Nagpur', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.5, waterLevel: 1.0, soilMoisture: 33, activeAlertsCount: 0, latitude: 21.1458, longitude: 79.0882 },
    { id: 'mh-str', name: 'Satara', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'LANDSLIDE', rainfall: 5.8, waterLevel: 1.2, soilMoisture: 42, activeAlertsCount: 0, latitude: 17.6805, longitude: 74.0183 },
  ],
  KL: [
    { id: 'kl-wyd', name: 'Wayanad', risk: 'WATCH', statusText: 'Moderate risk (Uptick)', disasterType: 'LANDSLIDE', rainfall: 12.4, waterLevel: 1.6, soilMoisture: 64, activeAlertsCount: 1, latitude: 11.6854, longitude: 76.1320, isMonitoredHub: true },
    { id: 'kl-idk', name: 'Idukki', risk: 'WATCH', statusText: 'Moderate risk (Highland)', disasterType: 'LANDSLIDE', rainfall: 11.2, waterLevel: 1.5, soilMoisture: 61, activeAlertsCount: 1, latitude: 9.8500, longitude: 76.9667 },
    { id: 'kl-ekm', name: 'Ernakulam (Kochi)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 6.8, waterLevel: 1.2, soilMoisture: 45, activeAlertsCount: 0, latitude: 9.9816, longitude: 76.2999 },
    { id: 'kl-kkd', name: 'Kozhikode', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 7.2, waterLevel: 1.3, soilMoisture: 46, activeAlertsCount: 0, latitude: 11.2588, longitude: 75.7804 },
    { id: 'kl-alp', name: 'Alappuzha', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 6.1, waterLevel: 1.2, soilMoisture: 48, activeAlertsCount: 0, latitude: 9.4981, longitude: 76.3388 },
    { id: 'kl-tvm', name: 'Thiruvananthapuram', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 5.2, waterLevel: 1.1, soilMoisture: 40, activeAlertsCount: 0, latitude: 8.5241, longitude: 76.9366 },
    { id: 'kl-pkd', name: 'Palakkad', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 5.5, waterLevel: 1.1, soilMoisture: 39, activeAlertsCount: 0, latitude: 10.7867, longitude: 76.6548 },
    { id: 'kl-tsr', name: 'Thrissur', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 6.4, waterLevel: 1.2, soilMoisture: 43, activeAlertsCount: 0, latitude: 10.5276, longitude: 76.2144 },
  ],
  TN: [
    { id: 'tn-chn', name: 'Chennai', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 5.0, waterLevel: 1.1, soilMoisture: 38, activeAlertsCount: 0, latitude: 13.0827, longitude: 80.2707, isMonitoredHub: true },
    { id: 'tn-nlg', name: 'Nilgiris (Ooty)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'LANDSLIDE', rainfall: 5.0, waterLevel: 1.0, soilMoisture: 45, activeAlertsCount: 0, latitude: 11.4102, longitude: 76.6950, isMonitoredHub: true },
    { id: 'tn-cbe', name: 'Coimbatore', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.8, waterLevel: 0.9, soilMoisture: 32, activeAlertsCount: 0, latitude: 11.0168, longitude: 76.9558 },
    { id: 'tn-mdu', name: 'Madurai', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.2, waterLevel: 0.9, soilMoisture: 30, activeAlertsCount: 0, latitude: 9.9252, longitude: 78.1198 },
    { id: 'tn-knc', name: 'Kanchipuram', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.8, waterLevel: 1.0, soilMoisture: 36, activeAlertsCount: 0, latitude: 12.8342, longitude: 79.7036 },
    { id: 'tn-cdl', name: 'Cuddalore', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 5.5, waterLevel: 1.1, soilMoisture: 40, activeAlertsCount: 0, latitude: 11.7480, longitude: 79.7714 },
    { id: 'tn-slm', name: 'Salem', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.5, waterLevel: 0.9, soilMoisture: 31, activeAlertsCount: 0, latitude: 11.6643, longitude: 78.1460 },
  ],
  DL: [
    { id: 'dl-ndl', name: 'New Delhi', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.2, waterLevel: 1.1, soilMoisture: 32, activeAlertsCount: 0, latitude: 28.6139, longitude: 77.2090, isMonitoredHub: true },
    { id: 'dl-cdl', name: 'Central Delhi', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.0, waterLevel: 1.1, soilMoisture: 31, activeAlertsCount: 0, latitude: 28.6517, longitude: 77.2219 },
    { id: 'dl-nd', name: 'North Delhi', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.5, waterLevel: 1.2, soilMoisture: 33, activeAlertsCount: 0, latitude: 28.7500, longitude: 77.1167 },
    { id: 'dl-sd', name: 'South Delhi', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.1, waterLevel: 1.0, soilMoisture: 30, activeAlertsCount: 0, latitude: 28.5355, longitude: 77.2100 },
    { id: 'dl-ymn', name: 'Yamuna Floodplain Zone', risk: 'WATCH', statusText: 'Moderate risk (Drainage)', disasterType: 'FLOOD', rainfall: 4.8, waterLevel: 1.8, soilMoisture: 52, activeAlertsCount: 1, latitude: 28.6700, longitude: 77.2400 },
  ],
  UK: [
    { id: 'uk-ddn', name: 'Dehradun', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'LANDSLIDE', rainfall: 9.8, waterLevel: 1.2, soilMoisture: 58, activeAlertsCount: 0, latitude: 30.3165, longitude: 78.0322, isMonitoredHub: true },
    { id: 'uk-chm', name: 'Chamoli', risk: 'WATCH', statusText: 'Moderate risk (Glacial / Slope)', disasterType: 'LANDSLIDE', rainfall: 14.5, waterLevel: 1.7, soilMoisture: 66, activeAlertsCount: 1, latitude: 30.4075, longitude: 79.3242 },
    { id: 'uk-ntl', name: 'Nainital', risk: 'WATCH', statusText: 'Moderate risk (Lake Basin)', disasterType: 'LANDSLIDE', rainfall: 11.2, waterLevel: 1.5, soilMoisture: 62, activeAlertsCount: 1, latitude: 29.3919, longitude: 79.4542 },
    { id: 'uk-hdw', name: 'Haridwar', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 6.5, waterLevel: 1.3, soilMoisture: 42, activeAlertsCount: 0, latitude: 29.9457, longitude: 78.1642 },
    { id: 'uk-rsh', name: 'Rishikesh', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 7.2, waterLevel: 1.4, soilMoisture: 46, activeAlertsCount: 0, latitude: 30.0869, longitude: 78.2676 },
    { id: 'uk-utk', name: 'Uttarkashi', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'LANDSLIDE', rainfall: 10.4, waterLevel: 1.4, soilMoisture: 55, activeAlertsCount: 0, latitude: 30.7268, longitude: 78.4354 },
  ],
  AS: [
    { id: 'as-gau', name: 'Kamrup Metro (Guwahati)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 11.2, waterLevel: 1.8, soilMoisture: 52, activeAlertsCount: 0, latitude: 26.1445, longitude: 91.7362, isMonitoredHub: true },
    { id: 'as-dbr', name: 'Dibrugarh', risk: 'WATCH', statusText: 'Moderate risk (Brahmaputra bank)', disasterType: 'FLOOD', rainfall: 15.6, waterLevel: 2.2, soilMoisture: 68, activeAlertsCount: 1, latitude: 27.4728, longitude: 94.9120 },
    { id: 'as-slc', name: 'Cachar (Silchar)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 10.5, waterLevel: 1.7, soilMoisture: 50, activeAlertsCount: 0, latitude: 24.8333, longitude: 92.7789 },
    { id: 'as-jht', name: 'Jorhat', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 9.8, waterLevel: 1.6, soilMoisture: 48, activeAlertsCount: 0, latitude: 26.7509, longitude: 94.2037 },
  ],
  GJ: [
    { id: 'gj-ahd', name: 'Ahmedabad', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.5, waterLevel: 1.0, soilMoisture: 30, activeAlertsCount: 0, latitude: 23.0225, longitude: 72.5714 },
    { id: 'gj-srt', name: 'Surat (Tapi Basin)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.8, waterLevel: 1.2, soilMoisture: 38, activeAlertsCount: 0, latitude: 21.1702, longitude: 72.8311 },
    { id: 'gj-ktc', name: 'Kutch', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'EARTHQUAKE', rainfall: 1.2, waterLevel: 0.8, soilMoisture: 20, activeAlertsCount: 0, latitude: 23.7337, longitude: 69.8597 },
    { id: 'gj-vad', name: 'Vadodara', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.9, waterLevel: 1.1, soilMoisture: 33, activeAlertsCount: 0, latitude: 22.3072, longitude: 73.1812 },
  ],
  UP: [
    { id: 'up-lko', name: 'Lucknow (Gomti Basin)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.2, waterLevel: 1.1, soilMoisture: 35, activeAlertsCount: 0, latitude: 26.8467, longitude: 80.9462 },
    { id: 'up-vns', name: 'Varanasi (Ganga Basin)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 5.0, waterLevel: 1.3, soilMoisture: 40, activeAlertsCount: 0, latitude: 25.3176, longitude: 82.9739 },
    { id: 'up-pry', name: 'Prayagraj (Sangam)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.8, waterLevel: 1.2, soilMoisture: 39, activeAlertsCount: 0, latitude: 25.4358, longitude: 81.8463 },
    { id: 'up-knp', name: 'Kanpur', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.1, waterLevel: 1.1, soilMoisture: 34, activeAlertsCount: 0, latitude: 26.4499, longitude: 80.3319 },
    { id: 'up-gkp', name: 'Gorakhpur (Rapti Basin)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 5.8, waterLevel: 1.4, soilMoisture: 44, activeAlertsCount: 0, latitude: 26.7606, longitude: 83.3732 },
  ],
  WB: [
    { id: 'wb-kol', name: 'Kolkata (Hooghly Basin)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 6.2, waterLevel: 1.3, soilMoisture: 42, activeAlertsCount: 0, latitude: 22.5726, longitude: 88.3639 },
    { id: 'wb-drj', name: 'Darjeeling', risk: 'WATCH', statusText: 'Moderate risk (Hill slope)', disasterType: 'LANDSLIDE', rainfall: 13.8, waterLevel: 1.5, soilMoisture: 65, activeAlertsCount: 1, latitude: 27.0410, longitude: 88.2663 },
    { id: 'wb-slg', name: 'Siliguri (Teesta Basin)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 8.5, waterLevel: 1.4, soilMoisture: 48, activeAlertsCount: 0, latitude: 26.7271, longitude: 88.3953 },
  ],
  TS: [
    { id: 'ts-hyd', name: 'Hyderabad (Musi Basin)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.1, waterLevel: 1.0, soilMoisture: 34, activeAlertsCount: 0, latitude: 17.3850, longitude: 78.4867, isMonitoredHub: true },
    { id: 'ts-wgl', name: 'Warangal', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 3.6, waterLevel: 0.9, soilMoisture: 31, activeAlertsCount: 0, latitude: 17.9689, longitude: 79.5941 },
  ],
  AP: [
    { id: 'ap-vzg', name: 'Visakhapatnam (Coastal)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 4.5, waterLevel: 1.1, soilMoisture: 37, activeAlertsCount: 0, latitude: 17.6868, longitude: 83.2185 },
    { id: 'ap-vjw', name: 'Vijayawada (Krishna Basin)', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'FLOOD', rainfall: 5.2, waterLevel: 1.2, soilMoisture: 40, activeAlertsCount: 0, latitude: 16.5062, longitude: 80.6480 },
  ],
  HP: [
    { id: 'hp-sml', name: 'Shimla', risk: 'SAFE', statusText: 'Low risk (Nominal)', disasterType: 'LANDSLIDE', rainfall: 8.4, waterLevel: 1.2, soilMoisture: 50, activeAlertsCount: 0, latitude: 31.1048, longitude: 77.1734 },
    { id: 'hp-kll', name: 'Kullu (Beas Basin)', risk: 'WATCH', statusText: 'Moderate risk (Flash Flood / Slope)', disasterType: 'LANDSLIDE', rainfall: 12.8, waterLevel: 1.6, soilMoisture: 63, activeAlertsCount: 1, latitude: 31.9579, longitude: 77.1095 },
  ],
};

/**
 * Returns all districts for a given state code
 */
export function getDistrictsForState(stateCode: string): DistrictItem[] {
  const state = INDIAN_STATES.find((s) => s.code === stateCode);
  const stateName = state ? state.name : stateCode;

  if (STATE_DISTRICTS_MAP[stateCode]) {
    return STATE_DISTRICTS_MAP[stateCode].map((d) => ({
      ...d,
      stateCode,
      stateName,
    }));
  }

  // Automatic generation for any state from its keyDistricts list
  if (state && state.keyDistricts && state.keyDistricts.length > 0) {
    return state.keyDistricts.map((dName, idx) => ({
      id: `${stateCode.toLowerCase()}-dist-${idx}`,
      name: dName,
      stateCode,
      stateName,
      risk: state.risk,
      statusText: state.risk === 'SAFE' ? 'Low risk (Nominal)' : 'Moderate risk (Advisory)',
      disasterType: 'FLOOD',
      rainfall: 4.2 + (idx * 0.5),
      waterLevel: 1.1 + (idx * 0.1),
      soilMoisture: 35 + (idx * 2),
      activeAlertsCount: state.risk === 'WATCH' ? 1 : 0,
      latitude: state.center[0] + (idx * 0.15 - 0.2),
      longitude: state.center[1] + (idx * 0.15 - 0.2),
    }));
  }

  // Fallback single capital district
  return [
    {
      id: `${stateCode.toLowerCase()}-cap`,
      name: state?.capital || stateName,
      stateCode,
      stateName,
      risk: state?.risk || 'SAFE',
      statusText: 'Low risk (Nominal)',
      disasterType: 'FLOOD',
      rainfall: 4.8,
      waterLevel: 1.2,
      soilMoisture: 38,
      activeAlertsCount: 0,
      latitude: state?.center[0] || 12.97,
      longitude: state?.center[1] || 77.59,
      isMonitoredHub: true,
    },
  ];
}

/**
 * Converts a DistrictItem into a full LocationItem for navigation & live simulation
 */
export function getDistrictLocationItem(district: DistrictItem): LocationItem {
  // Check if it matches a primary monitored location
  const existing = PRIMARY_MONITORED_LOCATIONS.find(
    (l) => l.name.toLowerCase() === district.name.toLowerCase() ||
           l.district?.toLowerCase() === district.name.toLowerCase() ||
           l.id === district.id
  );
  if (existing) return existing;

  return {
    id: `loc-dist-${district.id}`,
    name: district.name,
    state: district.stateName,
    stateCode: district.stateCode,
    district: district.name,
    type: 'district',
    latitude: district.latitude,
    longitude: district.longitude,
    siteId: `SITE_${district.id.replace(/[^a-zA-Z0-9]/g, '_').toUpperCase()}`,
    risk: district.risk,
    statusText: district.statusText,
    disasterType: district.disasterType,
    rainfall: district.rainfall,
    waterLevel: district.waterLevel,
    soilMoisture: district.soilMoisture,
    activeAlertsCount: district.activeAlertsCount,
  };
}
