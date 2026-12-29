import React from 'react';
import type { DisasterCategorySummary } from '../../types/dashboard';

interface DisasterOverviewSectionProps {
  categories: DisasterCategorySummary[];
  onSelectCategory?: (type: string) => void;
  selectedCategory?: string;
}

export const DisasterOverviewSection: React.FC<DisasterOverviewSectionProps> = ({
  categories,
  onSelectCategory,
  selectedCategory = 'ALL',
}) => {
  return (
    <div className="disaster-overview-section">
      <div className="panel-header-row">
        <div>
          <div className="panel-title-group">
            <span className="panel-title-icon">🛡️</span>
            <h3 className="panel-title">Disaster Monitoring</h3>
          </div>
          <p className="panel-subtitle">
            Supported hazard categories and prototype evaluation status
          </p>
        </div>
      </div>

      <div className="disaster-category-grid">
        {categories.map((cat) => {
          const isSelected = selectedCategory === cat.type;
          return (
            <div
              key={cat.type}
              className={`disaster-category-card ${isSelected ? 'is-selected' : ''} ${
                !cat.isSupported ? 'is-unsupported' : ''
              }`}
              onClick={() => onSelectCategory?.(cat.type)}
            >
              <div className="disaster-card-header">
                <span className="disaster-icon">{cat.icon}</span>
                <span className="disaster-name">{cat.name.toUpperCase()}</span>
                {cat.criticalCount > 0 && (
                  <span className="disaster-alert-tag critical">
                    {cat.criticalCount} Critical
                  </span>
                )}
                {cat.warningCount > 0 && cat.criticalCount === 0 && (
                  <span className="disaster-alert-tag warning">
                    {cat.warningCount} Warning
                  </span>
                )}
              </div>

              {cat.isSupported ? (
                <div className="disaster-stats-block">
                  <div className="disaster-stat-row">
                    <span className="stat-label">Monitored Locations:</span>
                    <strong className="stat-val">{cat.activeLocations}</strong>
                  </div>
                  <div className="disaster-stat-row">
                    <span className="stat-label">Critical Alerts:</span>
                    <strong className={`stat-val ${cat.criticalCount > 0 ? 'text-danger' : ''}`}>
                      {cat.criticalCount}
                    </strong>
                  </div>
                  <div className="disaster-stat-row">
                    <span className="stat-label">Warning Alerts:</span>
                    <strong className={`stat-val ${cat.warningCount > 0 ? 'text-amber' : ''}`}>
                      {cat.warningCount}
                    </strong>
                  </div>
                  <div className="disaster-status-badge active-engine">
                    ● {cat.statusMessage}
                  </div>
                </div>
              ) : (
                /* Explicit requirement: For unsupported disaster types, display "Prototype monitoring not active" */
                <div className="disaster-unsupported-block">
                  <div className="unsupported-badge">
                    ● Prototype monitoring not active
                  </div>
                  <p className="unsupported-note">
                    {cat.description} Analytical models for this hazard are not yet active for operational early action.
                  </p>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
