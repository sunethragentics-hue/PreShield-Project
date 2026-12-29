import React, { useState, useMemo } from 'react';
import type { HistoryEvent } from '../../types/dashboard';
import { getTrendInfo } from '../../utils/formatters';

interface HistoryTableProps {
  events: HistoryEvent[];
  onOpenDetails: (locationId: string) => void;
}

export const HistoryTable: React.FC<HistoryTableProps> = ({
  events,
  onOpenDetails,
}) => {
  const [search, setSearch] = useState<string>('');
  const [filterSeverity, setFilterSeverity] = useState<string>('ALL');

  const filteredEvents = useMemo(() => {
    return events.filter((evt) => {
      if (filterSeverity !== 'ALL' && evt.severity !== filterSeverity) {
        return false;
      }
      if (search.trim()) {
        const query = search.toLowerCase();
        return (
          evt.location.toLowerCase().includes(query) ||
          evt.event.toLowerCase().includes(query) ||
          evt.status.toLowerCase().includes(query) ||
          evt.description.toLowerCase().includes(query)
        );
      }
      return true;
    });
  }, [events, filterSeverity, search]);

  return (
    <div className="client-history-panel">
      {/* Header and Filter Controls */}
      <div className="panel-header-row">
        <div>
          <div className="panel-title-group">
            <span className="panel-title-icon">⏱️</span>
            <h3 className="panel-title">Hazard Event History</h3>
          </div>
          <p className="panel-subtitle">
            Chronological audit of state transitions and sensor condition events
          </p>
        </div>

        <div className="history-filter-controls">
          <input
            type="text"
            className="history-search-input"
            placeholder="Search location or event..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />

          <div className="filter-group">
            <span className="filter-label">Filter:</span>
            {['ALL', 'CRITICAL', 'WARNING', 'NORMAL'].map((s) => (
              <button
                key={s}
                type="button"
                className={`filter-btn ${filterSeverity === s ? 'active' : ''}`}
                onClick={() => setFilterSeverity(s)}
              >
                {s === 'ALL' ? 'All' : s.charAt(0) + s.slice(1).toLowerCase()}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* History Table */}
      <div className="history-table-container">
        <table className="client-history-table">
          <thead>
            <tr>
              <th>Time</th>
              <th>Location</th>
              <th>Event</th>
              <th>Status</th>
              <th>Trend</th>
              <th>Description</th>
              <th style={{ textAlign: 'right' }}>Action</th>
            </tr>
          </thead>
          <tbody>
            {filteredEvents.length === 0 ? (
              <tr>
                <td colSpan={7} className="table-empty-cell">
                  No event records match your filter criteria.
                </td>
              </tr>
            ) : (
              filteredEvents.map((evt) => {
                const trend = getTrendInfo(evt.trend);
                const isCritical = evt.severity === 'CRITICAL';
                const isWarning = evt.severity === 'WARNING';

                return (
                  <tr key={evt.id} className="history-table-row">
                    <td className="col-time font-mono">{evt.time}</td>
                    <td className="col-location">
                      <strong>{evt.location}</strong>
                    </td>
                    <td className="col-event">
                      <span className="event-tag">
                        {evt.disasterType === 'FLOOD' ? '🌧️ ' : '⛰️ '}
                        {evt.event}
                      </span>
                    </td>
                    <td className="col-status">
                      <span
                        className={`status-pill-badge ${
                          isCritical
                            ? 'pill-critical'
                            : isWarning
                            ? 'pill-warning'
                            : 'pill-normal'
                        }`}
                      >
                        {isCritical ? '🔴 ' : isWarning ? '🟡 ' : '🟢 '}
                        {evt.status}
                      </span>
                    </td>
                    <td className="col-trend">
                      <span className={`trend-arrow ${trend.class}`}>{trend.arrow}</span>{' '}
                      <span className="trend-label">{trend.label}</span>
                    </td>
                    <td className="col-desc">{evt.description}</td>
                    <td className="col-action" style={{ textAlign: 'right' }}>
                      <button
                        type="button"
                        className="btn-table-view"
                        onClick={() => onOpenDetails(evt.locationId)}
                      >
                        View Details
                      </button>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
