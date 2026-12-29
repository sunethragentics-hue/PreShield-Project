import React, { useState, useEffect } from 'react';
import './App.css';
import { useDisasterData } from './hooks/useDisasterData';
import {
  LandingPage,
  AppHeader,
  OverviewPage,
  EarthWakePage,
  RegionalMapPage,
  AlertsPage,
  SensorsPage,
  SimplifiedHistoryPage,
  SystemStatusPage,
  SettingsPage,
  type MainTabType,
} from './components';
import {
  PRIMARY_MONITORED_LOCATIONS,
  getPrimaryLocationForState,
  type LocationItem,
  type StateGeoInfo,
} from './data/indiaLocations';

export const App: React.FC = () => {
  // Theme state: Default Light (per prompt requirement)
  const [currentTheme, setCurrentTheme] = useState<'light' | 'dark'>(() => {
    const saved = localStorage.getItem('preshield_theme');
    return (saved === 'dark' || saved === 'light') ? saved : 'light';
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', currentTheme);
    localStorage.setItem('preshield_theme', currentTheme);
  }, [currentTheme]);

  const toggleTheme = () => {
    setCurrentTheme((prev) => (prev === 'light' ? 'dark' : 'light'));
  };

  // High-level application view: 'landing' (Location Selection) | 'app' (Location Dashboard)
  const [currentView, setCurrentView] = useState<'landing' | 'app'>('landing');

  // Currently selected location: Default to Mysuru, Karnataka
  const [currentLocation, setCurrentLocation] = useState<LocationItem>(PRIMARY_MONITORED_LOCATIONS[0]);

  // Dashboard active tab
  const [activeTab, setActiveTab] = useState<MainTabType>('overview');

  // Selected sensor for deep view
  const [selectedSensorKey, setSelectedSensorKey] = useState<string>('rainfall');

  // Hook connecting to FastAPI Backend & demonstration data adapter
  const {
    connected,
    loading,
    actionLoading,
    lastUpdated,
    autoRefresh,
    setAutoRefresh,
    refreshData,
    selectedLocationId,
    setSelectedLocationId,
    selectedLocation,
    locations,
    activeEvents,
    historyEvents,
    triggerDisasterDemo,

    // Simulation controls
    simDisasterType,
    setSimDisasterType,
    simLocationId,
    setSimLocationId,
    simStep,
    simMaxSteps,
    simIsPlaying,
    playSimulation,
    pauseSimulation,
    stepForwardSimulation,
    resetSimulation,
    jumpToSimulationStep,
    applyCustomScenario,
  } = useDisasterData();

  // Sync selected location ID with backend adapter and simulator target
  useEffect(() => {
    if (currentLocation.id) {
      if (currentLocation.id !== selectedLocationId) {
        setSelectedLocationId(currentLocation.id);
      }
      if (currentLocation.id !== simLocationId) {
        setSimLocationId(currentLocation.id);
      }
    }
  }, [currentLocation, selectedLocationId, setSelectedLocationId, simLocationId, setSimLocationId]);

  // Handler when selecting a city/district location
  const handleSelectLocation = (loc: LocationItem) => {
    setCurrentLocation(loc);
    setSelectedLocationId(loc.id);
    setSimLocationId(loc.id);
    setCurrentView('app');
    setActiveTab('overview');
  };

  // Handler when selecting a state from India map
  const handleSelectState = (state: StateGeoInfo) => {
    const primaryLoc = getPrimaryLocationForState(state.code);
    setCurrentLocation(primaryLoc);
    setSelectedLocationId(primaryLoc.id);
    setSimLocationId(primaryLoc.id);
    setCurrentView('app');
    setActiveTab('overview');
  };

  // Handler when user clicks on a sensor card from Overview
  const handleOpenSensorDetails = (sensorKey?: string) => {
    if (sensorKey) {
      setSelectedSensorKey(sensorKey);
    }
    setActiveTab('sensors');
  };

  // Return to India Map landing page
  const handleReturnToLanding = () => {
    setCurrentView('landing');
  };

  // 1. LANDING PAGE VIEW (Extremely clean, purpose: SELECT A LOCATION)
  if (currentView === 'landing') {
    return (
      <LandingPage
        onSelectLocation={handleSelectLocation}
        onSelectState={handleSelectState}
        currentTheme={currentTheme}
        onToggleTheme={toggleTheme}
      />
    );
  }

  // 2. DASHBOARD VIEW (Once a location is selected, the entire application uses that location)
  return (
    <div className="ps-app">
      {/* Clean Top Header & Navigation */}
      <AppHeader
        currentLocation={currentLocation}
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        onChangeLocation={handleSelectLocation}
        onReturnToLanding={handleReturnToLanding}
        activeAlertsCount={activeEvents.length}
        currentTheme={currentTheme}
        onToggleTheme={toggleTheme}
        connected={connected}
      />

      {/* Main Content Area */}
      <main style={{ flex: 1 }}>
        {/* OVERVIEW TAB: What is happening? Why? What next? What to do? */}
        {activeTab === 'overview' && (
          <OverviewPage
            locationItem={currentLocation}
            monitoredLocation={selectedLocation}
            activeEvents={activeEvents}
            onOpenSensorDetails={handleOpenSensorDetails}
            onOpenAlertsTab={() => setActiveTab('alerts')}
            onChangeLocationClick={handleReturnToLanding}
            simDisasterType={simDisasterType}
            onSelectSimDisasterType={setSimDisasterType}
            simStep={simStep}
            simMaxSteps={simMaxSteps}
            simIsPlaying={simIsPlaying}
            onPlaySimulation={playSimulation}
            onPauseSimulation={pauseSimulation}
            onStepForwardSimulation={stepForwardSimulation}
            onResetSimulation={resetSimulation}
            onJumpSimulationStep={jumpToSimulationStep}
            onApplyCustomScenario={applyCustomScenario}
            actionLoading={actionLoading}
          />
        )}

        {/* MAP TAB: Regional Geospatial View */}
        {activeTab === 'map' && (
          <RegionalMapPage
            currentLocation={currentLocation}
            locations={locations}
            onSelectAndNavigate={(locItem) => {
              setCurrentLocation(locItem);
              setSelectedLocationId(locItem.id);
              setActiveTab('overview');
            }}
            onChangeLocationClick={handleReturnToLanding}
          />
        )}

        {/* EARTH WAKE TAB: Visual, simple seismic & subsurface activity */}
        {activeTab === 'earthwake' && (
          <EarthWakePage
            locationItem={currentLocation}
            monitoredLocation={selectedLocation}
            onChangeLocationClick={handleReturnToLanding}
          />
        )}

        {/* ALERTS TAB: Active and historical advisories */}
        {activeTab === 'alerts' && (
          <AlertsPage
            currentLocation={currentLocation}
            activeEvents={activeEvents}
            onChangeLocationClick={handleReturnToLanding}
          />
        )}

        {/* SENSORS TAB (under More): Detailed curves, stats & technical details */}
        {activeTab === 'sensors' && (
          <SensorsPage
            currentLocation={currentLocation}
            monitoredLocation={selectedLocation}
            initialSensorKey={selectedSensorKey}
            onChangeLocationClick={handleReturnToLanding}
          />
        )}

        {/* HISTORY TAB (under More): Event log timeline */}
        {activeTab === 'history' && (
          <SimplifiedHistoryPage
            currentLocation={currentLocation}
            historyEvents={historyEvents}
            onChangeLocationClick={handleReturnToLanding}
          />
        )}

        {/* SYSTEM STATUS TAB (under More): Infrastructure health & developer sandbox */}
        {activeTab === 'status' && (
          <SystemStatusPage
            currentLocation={currentLocation}
            connected={connected}
            lastUpdated={lastUpdated}
            loading={loading}
            onRefresh={refreshData}
            onTriggerDemo={triggerDisasterDemo}
            onChangeLocationClick={handleReturnToLanding}
          />
        )}

        {/* SETTINGS TAB (under More): App preferences */}
        {activeTab === 'settings' && (
          <SettingsPage
            currentLocation={currentLocation}
            currentTheme={currentTheme}
            onToggleTheme={toggleTheme}
            autoRefresh={autoRefresh}
            onToggleAutoRefresh={setAutoRefresh}
            onChangeLocationClick={handleReturnToLanding}
          />
        )}
      </main>

      {/* Clean Footer */}
      <footer className="ps-footer">
        <div className="ps-footer-inner">
          <div>
            <strong>PRE-SHIELD</strong> • Early environmental hazard &amp; predictive action system
          </div>
          <div>
            📍 {currentLocation.name}, {currentLocation.state} • {lastUpdated ? `Synced ${lastUpdated.toLocaleTimeString()}` : 'Live'}
          </div>
        </div>
      </footer>
    </div>
  );
};

export default App;
