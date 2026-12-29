import React from 'react';

export type TabId = 
  | 'overview'
  | 'telemetry'
  | 'analysis'
  | 'state'
  | 'alerts'
  | 'learning'
  | 'observability';

interface NavigationProps {
  activeTab: TabId;
  onSelectTab: (tab: TabId) => void;
  alertCount?: number;
  anomaliesCount?: number;
}

interface NavItem {
  id: TabId;
  label: string;
  icon: string;
  badge?: number;
}

export const Navigation: React.FC<NavigationProps> = ({
  activeTab,
  onSelectTab,
  alertCount = 0,
  anomaliesCount = 0,
}) => {
  const navItems: NavItem[] = [
    { id: 'overview', label: 'System Overview', icon: '📊' },
    { id: 'telemetry', label: 'Sensor Telemetry', icon: '🌊', badge: anomaliesCount > 0 ? anomaliesCount : undefined },
    { id: 'analysis', label: 'Trends & Evidence', icon: '📈' },
    { id: 'state', label: 'State & Decisions', icon: '⚖️' },
    { id: 'alerts', label: 'Alerts & Windows', icon: '🚨', badge: alertCount > 0 ? alertCount : undefined },
    { id: 'learning', label: 'Adaptive Learning', icon: '🧠' },
    { id: 'observability', label: 'Traces & Audit', icon: '🔍' },
  ];

  return (
    <nav className="nav-container">
      <div className="nav-tabs-wrapper">
        {navItems.map((item) => {
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              id={`nav-tab-${item.id}`}
              className={`nav-tab-button ${isActive ? 'active' : ''}`}
              onClick={() => onSelectTab(item.id)}
            >
              <span className="nav-icon">{item.icon}</span>
              <span className="nav-label">{item.label}</span>
              {item.badge !== undefined && (
                <span className={`nav-badge ${item.id === 'alerts' ? 'badge-alert' : 'badge-anomaly'}`}>
                  {item.badge}
                </span>
              )}
            </button>
          );
        })}
      </div>
    </nav>
  );
};
