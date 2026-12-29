import React, { useState } from 'react';

export const ClientExplainer: React.FC = () => {
  const [expanded, setExpanded] = useState<boolean>(true);

  return (
    <div className="client-explainer-card">
      <div className="explainer-header" onClick={() => setExpanded(!expanded)}>
        <div className="explainer-title-row">
          <span className="font-mono">📘</span>
          <span className="explainer-title">
            Client Briefing Guide: How PRE-SHIELD Operates (Phases 1–10)
          </span>
          <span className="badge badge-info">Executive Summary</span>
        </div>
        <button className="explainer-toggle-btn">
          {expanded ? 'Hide Briefing ▲' : 'Show Briefing ▼'}
        </button>
      </div>

      {expanded && (
        <div className="explainer-steps-grid">
          <div className="explainer-step">
            <span className="step-num">STAGE 01</span>
            <h4 className="step-title">Telemetry &amp; Baselines</h4>
            <p className="step-desc">
              Ingests 3 physical sensor streams (Rainfall, River Stage, Soil Moisture). Evaluates statistical z-score deviations against historical Gaussian baselines (μ ± σ).
            </p>
          </div>

          <div className="explainer-step">
            <span className="step-num">STAGE 02</span>
            <h4 className="step-title">Evidence &amp; State Machine</h4>
            <p className="step-desc">
              Classifies rates of change (Rising/Falling/Stable) and fuses multi-sensor evidence to advance the deterministic state machine ($S0 \to S5$) with controlled recovery.
            </p>
          </div>

          <div className="explainer-step">
            <span className="step-num">STAGE 03</span>
            <h4 className="step-title">Action Windows (AWE &amp; RAI)</h4>
            <p className="step-desc">
              Formulates the Risk Assessment Index (RAI) and calculates the proactive response window in minutes (AWE) <em>before</em> peak hazard threshold impact.
            </p>
          </div>

          <div className="explainer-step">
            <span className="step-num">STAGE 04</span>
            <h4 className="step-title">Explainability &amp; Audit</h4>
            <p className="step-desc">
              Every state transition provides machine-readable causal factor attribution, simulated multi-channel alert routing, and immutable 13-stage execution audit logs.
            </p>
          </div>
        </div>
      )}
    </div>
  );
};
