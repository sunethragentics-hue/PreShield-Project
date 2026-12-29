import React from 'react';
import type { DisasterType } from '../../api/types';

interface DemoScenarioBarProps {
  onTriggerDisasterDemo: (type: DisasterType) => void;
  onTriggerScenario: (type: string) => void;
  loading: boolean;
}

export const DemoScenarioBar: React.FC<DemoScenarioBarProps> = ({
  onTriggerDisasterDemo,
  onTriggerScenario,
  loading,
}) => {
  return (
    <div className="demo-scenario-strip">
      <div className="demo-strip-label">
        <span className="demo-badge">INTERACTIVE DEMO</span>
        <span className="demo-instruction">
          Simulate hazard scenarios on live PRE-SHIELD backend:
        </span>
      </div>

      <div className="demo-strip-buttons">
        <button
          type="button"
          className="demo-btn demo-btn-flood"
          disabled={loading}
          onClick={() => onTriggerDisasterDemo('FLOOD')}
          title="Simulate rapid precipitation & surface water level surge"
        >
          <span>🌧️ Flood Surge Demo</span>
        </button>

        <button
          type="button"
          className="demo-btn demo-btn-landslide"
          disabled={loading}
          onClick={() => onTriggerDisasterDemo('LANDSLIDE')}
          title="Simulate hillside saturation & ground tilt displacement"
        >
          <span>⛰️ Landslide Warning Demo</span>
        </button>

        <button
          type="button"
          className="demo-btn demo-btn-normal"
          disabled={loading}
          onClick={() => onTriggerScenario('NORMAL')}
          title="Reset all sensors to safe baseline conditions"
        >
          <span>🟢 Reset to Normal Baseline</span>
        </button>

        <button
          type="button"
          className="demo-btn demo-btn-degraded"
          disabled={loading}
          onClick={() => onTriggerScenario('SENSOR_DEGRADED')}
          title="Simulate degraded sensor quality & anomaly handling"
        >
          <span>⚠️ Degraded Sensor Check</span>
        </button>
      </div>

      {loading && (
        <div className="demo-loading-indicator">
          <span className="spinning">⏳</span> Executing analytical pipeline...
        </div>
      )}
    </div>
  );
};
