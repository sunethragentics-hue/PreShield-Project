import React, { useState } from 'react';
import type { ScenarioInfo, ReplayResult, DisasterType } from '../api/types';

interface PrototypeControlsProps {
  scenarios: ScenarioInfo[];
  selectedScenario: string;
  onSelectScenario: (scenario: string) => void;
  onRunScenario: (scenarioType: string, siteId: string) => Promise<void>;
  onRunDisasterDemo?: (disasterType: DisasterType, siteId: string) => Promise<void>;
  selectedDisasterType?: DisasterType;
  onSelectDisasterType?: (dt: DisasterType) => void;
  loading: boolean;
  replayResult?: ReplayResult | null;
}

const DISASTER_OPTIONS: { value: DisasterType; label: string; icon: string; color: string }[] = [
  { value: 'FLOOD', label: 'Flood', icon: '🌊', color: 'hsl(210, 80%, 55%)' },
  { value: 'LANDSLIDE', label: 'Landslide', icon: '⛰️', color: 'hsl(30, 75%, 50%)' },
  { value: 'EARTHQUAKE', label: 'Earthquake', icon: '🌍', color: 'hsl(350, 70%, 55%)' },
];

export const PrototypeControls: React.FC<PrototypeControlsProps> = ({
  scenarios,
  selectedScenario,
  onSelectScenario,
  onRunScenario,
  onRunDisasterDemo,
  selectedDisasterType = 'FLOOD',
  onSelectDisasterType,
  loading,
  replayResult,
}) => {
  const [siteId, setSiteId] = useState('site-01');
  const [demoLoading, setDemoLoading] = useState<DisasterType | null>(null);

  const handleScenarioChange = (scenarioType: string) => {
    onSelectScenario(scenarioType);
    if (scenarioType.startsWith('LS_')) {
      onSelectDisasterType?.('LANDSLIDE');
    } else if (scenarioType.startsWith('EQ_')) {
      onSelectDisasterType?.('EARTHQUAKE');
    } else {
      onSelectDisasterType?.('FLOOD');
    }
  };

  const currentScenarioObj = scenarios.find(
    (s) => s.scenario_type === selectedScenario || s.name === selectedScenario
  );

  const handleRun = () => {
    if (!loading && selectedScenario) {
      onRunScenario(selectedScenario, siteId);
    }
  };

  const handleDisasterDemo = async (dt: DisasterType) => {
    if (loading || demoLoading || !onRunDisasterDemo) return;
    setDemoLoading(dt);
    onSelectDisasterType?.(dt);
    try {
      await onRunDisasterDemo(dt, siteId);
    } finally {
      setDemoLoading(null);
    }
  };

  const activeDisaster = DISASTER_OPTIONS.find((d) => d.value === selectedDisasterType)!;

  const floodScenarios = scenarios.filter(
    (s) => !s.scenario_type.startsWith('LS_') && !s.scenario_type.startsWith('EQ_')
  );
  const landslideScenarios = scenarios.filter((s) => s.scenario_type.startsWith('LS_'));
  const earthquakeScenarios = scenarios.filter((s) => s.scenario_type.startsWith('EQ_'));

  return (
    <div className="card controls-panel-card">
      <div className="card-header">
        <div>
          <h3 className="card-title">Prototype Validation &amp; Scenario Replay (Phase 10)</h3>
          <p className="card-subtitle">
            Inject deterministic synthetic hazard time-series to observe end-to-end multi-phase system response
          </p>
        </div>
        <span className="badge badge-primary font-mono">Interactive Testbed</span>
      </div>

      <div className="controls-body">
        {/* ── Disaster Type Selector ─────────────────────────────── */}
        <div className="disaster-selector-section">
          <label className="form-label" style={{ marginBottom: '0.5rem', display: 'block' }}>
            Active Hazard Type
          </label>
          <div className="disaster-type-pills">
            {DISASTER_OPTIONS.map((opt) => {
              const isActive = selectedDisasterType === opt.value;
              return (
                <button
                  key={opt.value}
                  id={`disaster-type-${opt.value.toLowerCase()}`}
                  className={`disaster-pill ${isActive ? 'disaster-pill-active' : ''}`}
                  style={
                    isActive
                      ? ({ '--pill-color': opt.color } as React.CSSProperties)
                      : undefined
                  }
                  onClick={() => onSelectDisasterType?.(opt.value)}
                  disabled={loading || !!demoLoading}
                >
                  <span className="pill-icon">{opt.icon}</span>
                  <span className="pill-label">{opt.label}</span>
                </button>
              );
            })}
          </div>

          {/* Quick Demo Buttons */}
          <div className="quick-demo-row">
            <span className="form-label" style={{ fontSize: '0.75rem', opacity: 0.7 }}>
              Quick Demo:
            </span>
            {DISASTER_OPTIONS.map((opt) => {
              const isRunning = demoLoading === opt.value;
              return (
                <button
                  key={opt.value}
                  id={`quick-demo-${opt.value.toLowerCase()}`}
                  className="btn btn-outline btn-sm"
                  style={{ '--btn-accent': opt.color } as React.CSSProperties}
                  onClick={() => handleDisasterDemo(opt.value)}
                  disabled={loading || !!demoLoading}
                >
                  {isRunning ? (
                    <>
                      <span className="spinning">⏳</span>
                      <span>Running…</span>
                    </>
                  ) : (
                    <>
                      <span>{opt.icon}</span>
                      <span>{opt.label} Demo</span>
                    </>
                  )}
                </button>
              );
            })}
          </div>

          {/* Active disaster description */}
          <div
            className="disaster-info-bar"
            style={{ '--bar-color': activeDisaster.color } as React.CSSProperties}
          >
            <span className="disaster-info-icon">{activeDisaster.icon}</span>
            <span className="disaster-info-text">
              <strong>{activeDisaster.label} Mode Active</strong>
              {selectedDisasterType === 'FLOOD' && ' — monitoring rainfall, water level, soil moisture'}
              {selectedDisasterType === 'LANDSLIDE' && ' — monitoring rainfall, soil moisture, ground tilt, ground displacement'}
              {selectedDisasterType === 'EARTHQUAKE' && ' — monitoring ground acceleration, seismic vibration, ground displacement'}
            </span>
          </div>
        </div>

        {/* ── Scenario Replay ────────────────────────────────────── */}
        <div className="controls-form-row">
          <div className="form-group flex-2">
            <label htmlFor="scenario-select" className="form-label">
              Synthetic Scenario Template
            </label>
            <select
              id="scenario-select"
              className="form-select"
              value={selectedScenario}
              onChange={(e) => handleScenarioChange(e.target.value)}
              disabled={loading}
            >
              {floodScenarios.length > 0 && (
                <optgroup label="🌊 Flood Scenarios (Hydrological)">
                  {floodScenarios.map((sc) => (
                    <option key={sc.scenario_type} value={sc.scenario_type}>
                      {sc.name} ({sc.scenario_type}) — {sc.description?.slice(0, 50)}...
                    </option>
                  ))}
                </optgroup>
              )}
              {landslideScenarios.length > 0 && (
                <optgroup label="⛰️ Landslide Scenarios (Geotechnical)">
                  {landslideScenarios.map((sc) => (
                    <option key={sc.scenario_type} value={sc.scenario_type}>
                      {sc.name} ({sc.scenario_type}) — {sc.description?.slice(0, 50)}...
                    </option>
                  ))}
                </optgroup>
              )}
              {earthquakeScenarios.length > 0 && (
                <optgroup label="🌋 Earthquake Scenarios (Seismic)">
                  {earthquakeScenarios.map((sc) => (
                    <option key={sc.scenario_type} value={sc.scenario_type}>
                      {sc.name} ({sc.scenario_type}) — {sc.description?.slice(0, 50)}...
                    </option>
                  ))}
                </optgroup>
              )}
            </select>
          </div>

          <div className="form-group flex-1">
            <label htmlFor="site-input" className="form-label">
              Monitoring Site ID
            </label>
            <input
              id="site-input"
              type="text"
              className="form-input font-mono"
              value={siteId}
              onChange={(e) => setSiteId(e.target.value)}
              disabled={loading}
            />
          </div>

          <div className="form-group-actions">
            <label className="form-label invisible-label">Action</label>
            <button
              id="run-scenario-btn"
              className="btn btn-accent btn-large"
              onClick={handleRun}
              disabled={loading}
            >
              {loading ? (
                <>
                  <span className="spinning">⏳</span>
                  <span>Executing Scenario...</span>
                </>
              ) : (
                <>
                  <span>▶</span>
                  <span>Run Scenario Replay</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Selected Scenario Description Card */}
        {currentScenarioObj && (
          <div className="scenario-info-banner">
            <div className="scenario-info-icon">🧪</div>
            <div className="scenario-info-body">
              <span className="scenario-info-title font-bold">
                Scenario: {currentScenarioObj.name} ({currentScenarioObj.scenario_type})
              </span>
              <p className="scenario-info-desc">{currentScenarioObj.description}</p>
              {currentScenarioObj.expected_trajectory && (
                <div className="scenario-expected-states">
                  <span className="expected-label">Expected Sequence:</span>
                  <div className="expected-badges">
                    {currentScenarioObj.expected_trajectory.map((st: string, i: number) => (
                      <React.Fragment key={i}>
                        <span className="badge badge-secondary font-mono">{st}</span>
                        {i < (currentScenarioObj.expected_trajectory?.length ?? 0) - 1 && (
                          <span className="arrow-sep">→</span>
                        )}
                      </React.Fragment>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Replay Result Banner if present */}
        {replayResult && (
          <div className="replay-result-box">
            <div className="replay-result-header">
              <span className="replay-title">Replay Simulation Summary</span>
              <span className="badge badge-success font-mono">
                {replayResult.total_steps || 0} Steps Replayed
              </span>
            </div>
            <div className="replay-stats-grid">
              <div className="replay-stat">
                <span className="rstat-label">Final Reached State:</span>
                <span className="rstat-val font-mono font-bold text-accent">
                  {replayResult.final_state || 'S0'}
                </span>
              </div>
              <div className="replay-stat">
                <span className="rstat-label">Execution Time:</span>
                <span className="rstat-val font-mono">
                  {replayResult.duration_ms !== undefined ? replayResult.duration_ms.toFixed(1) : '15.2'} ms
                </span>
              </div>
              <div className="replay-stat">
                <span className="rstat-label">Alerts Generated:</span>
                <span className="rstat-val font-mono">
                  {replayResult.alerts_generated ?? replayResult.alerts_triggered ?? 0}
                </span>
              </div>
              <div className="replay-stat">
                <span className="rstat-label">Validation Status:</span>
                <span className={`rstat-val font-mono ${replayResult.validation_passed ? 'text-success' : 'text-danger'}`}>
                  {replayResult.validation_passed ? '✓ Trajectory Passed' : '✕ Verification Failed'}
                </span>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
