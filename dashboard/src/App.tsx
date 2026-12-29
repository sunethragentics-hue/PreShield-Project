import React, { useState, useEffect } from 'react';
import './App.css';
import { useDisasterData } from './hooks/useDisasterData';
import {
  LandingPage,
  AppHeader,
  OverviewPage,
  EarthWakePage,
  RegionalMapPage,
  Sensor3DPage,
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
  const [currentTheme, setCurrentTheme] = useState<'light' | 'dark'>(() => {
    const saved = localStorage.getItem('preshield_theme');
    return saved === 'dark' || saved === 'light' ? saved : 'light';
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', currentTheme);
    localStorage.setItem('preshield_theme', currentTheme);
  }, [currentTheme]);

  const toggleTheme = () => {
    setCurrentTheme((prev) => (prev === 'light' ? 'dark' : 'light'));
  };

  const [currentView, setCurrentView] = useState<'landing' | 'app'>('landing');
  const [currentLocation, setCurrentLocation] = useState<LocationItem>(PRIMARY_MONITORED_LOCATIONS[0]);
  const [activeTab, setActiveTab] = useState<MainTabType>('overview');
  const [selectedSensorKey, setSelectedSensorKey] = useState<string>('rainfall');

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

  const handleSelectLocation = (loc: LocationItem) => {
    setCurrentLocation(loc);
    setSelectedLocationId(loc.id);
    setSimLocationId(loc.id);
    setCurrentView('app');
    setActiveTab('overview');
  };

  const handleSelectState = (state: StateGeoInfo) => {
    const primaryLoc = getPrimaryLocationForState(state.code);
    setCurrentLocation(primaryLoc);
    setSelectedLocationId(primaryLoc.id);
    setSimLocationId(primaryLoc.id);
    setCurrentView('app');
    setActiveTab('overview');
  };

  const handleOpenSensorDetails = (sensorKey?: string) => {
    if (sensorKey) setSelectedSensorKey(sensorKey);
    setActiveTab('sensors');
  };

  const handleReturnToLanding = () => {
    setCurrentView('landing');
  };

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

  return (
    <div className="sui-shell">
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

      <main style={{ flex: 1 }}>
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

        {activeTab === 'map' && (
          <RegionalMapPage
            currentLocation={currentLocation}
            locations={locations}
            onSelectAndNavigate={handleSelectLocation}
            onChangeLocationClick={handleReturnToLanding}
          />
        )}

        {activeTab === 'model3d' && (
          <Sensor3DPage currentTheme={currentTheme} />
        )}

        {activeTab === 'alerts' && (
          <AlertsPage
            currentLocation={currentLocation}
            activeEvents={activeEvents}
            historyEvents={historyEvents}
            onChangeLocationClick={handleReturnToLanding}
          />
        )}

        {activeTab === 'earthwake' && (
          <EarthWakePage
            locationItem={currentLocation}
            monitoredLocation={selectedLocation}
            onChangeLocationClick={handleReturnToLanding}
          />
        )}

        {activeTab === 'sensors' && (
          <SensorsPage
            currentLocation={currentLocation}
            monitoredLocation={selectedLocation}
            initialSensorKey={selectedSensorKey}
            onChangeLocationClick={handleReturnToLanding}
          />
        )}

        {activeTab === 'history' && (
          <SimplifiedHistoryPage
            currentLocation={currentLocation}
            historyEvents={historyEvents}
            onChangeLocationClick={handleReturnToLanding}
          />
        )}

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

      <footer className="sui-footer">
        PRE-SHIELD • {currentLocation.name}, {currentLocation.state}
        {lastUpdated ? ` • Updated ${lastUpdated.toLocaleTimeString()}` : ''}
      </footer>
    </div>
  );
};

export default App;
