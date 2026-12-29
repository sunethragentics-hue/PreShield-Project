import React from 'react';
import type { SummaryStats } from '../../types/dashboard';

interface TopSummaryCardsProps {
  stats: SummaryStats;
  onFilterSeverity?: (severity: string) => void;
}

export const TopSummaryCards: React.FC<TopSummaryCardsProps> = ({
  stats,
  onFilterSeverity,
}) => {
  return (
    <div className="client-summary-cards-grid">
      {/* 1. Monitored Locations */}
      <div
        className="client-summary-card card-monitored"
        onClick={() => onFilterSeverity?.('ALL')}
        title="View all monitored locations"
      >
        <div className="card-top-row">
          <span className="card-kpi-label">Monitored Locations</span>
          <span className="card-kpi-icon">📍</span>
        </div>
        <div className="card-kpi-val">{stats.monitoredLocations}</div>
        <div className="card-kpi-sub">
          <span>Active regional sensor stations</span>
        </div>
      </div>

      {/* 2. Active Events */}
      <div
        className={`client-summary-card card-active-events ${stats.activeEvents > 0 ? 'has-events' : ''}`}
        onClick={() => onFilterSeverity?.('WARNING')}
        title="Locations requiring attention"
      >
        <div className="card-top-row">
          <span className="card-kpi-label">Active Events</span>
          <span className="card-kpi-icon">⚠️</span>
        </div>
        <div className="card-kpi-val text-warning">{stats.activeEvents}</div>
        <div className="card-kpi-sub">
          <span>{stats.activeEvents > 0 ? 'Elevated hazard alerts' : 'No active alerts'}</span>
        </div>
      </div>

      {/* 3. Normal Locations */}
      <div
        className="client-summary-card card-normal"
        onClick={() => onFilterSeverity?.('NORMAL')}
        title="Filter normal locations"
      >
        <div className="card-top-row">
          <span className="card-kpi-label">Normal Locations</span>
          <span className="card-kpi-icon">🟢</span>
        </div>
        <div className="card-kpi-val text-success">{stats.normalLocations}</div>
        <div className="card-kpi-sub">
          <span>Safe baseline parameters</span>
        </div>
      </div>

      {/* 4. Warning Locations */}
      <div
        className="client-summary-card card-warning"
        onClick={() => onFilterSeverity?.('WARNING')}
        title="Filter warning locations"
      >
        <div className="card-top-row">
          <span className="card-kpi-label">Warning Locations</span>
          <span className="card-kpi-icon">🟡</span>
        </div>
        <div className="card-kpi-val text-amber">{stats.warningLocations}</div>
        <div className="card-kpi-sub">
          <span>Advisory & rising trends</span>
        </div>
      </div>

      {/* 5. Critical Locations */}
      <div
        className="client-summary-card card-critical"
        onClick={() => onFilterSeverity?.('CRITICAL')}
        title="Filter critical locations"
      >
        <div className="card-top-row">
          <span className="card-kpi-label">Critical Locations</span>
          <span className="card-kpi-icon">🔴</span>
        </div>
        <div className="card-kpi-val text-danger">{stats.criticalLocations}</div>
        <div className="card-kpi-sub">
          <span>Immediate action window</span>
        </div>
      </div>
    </div>
  );
};
