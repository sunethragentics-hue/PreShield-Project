import React from 'react';
import type { EvidenceSnapshot, TemporalFeature } from '../api/types';

interface TemporalTrendsProps {
  evidence: EvidenceSnapshot | null | undefined;
}

export const TemporalTrends: React.FC<TemporalTrendsProps> = ({ evidence }) => {
  if (!evidence) {
    return (
      <div className="card">
        <p className="text-muted">No temporal trend features evaluated in this window.</p>
      </div>
    );
  }

  const features: (TemporalFeature | null)[] = [
    evidence.rainfall_feature,
    evidence.water_level_feature,
    evidence.soil_moisture_feature,
  ].filter(Boolean);

  if (features.length === 0) {
    return (
      <div className="card">
        <p className="text-muted">No active parameter features in evidence snapshot.</p>
      </div>
    );
  }

  return (
    <div className="card trends-panel-card">
      <div className="card-header">
        <div>
          <h3 className="card-title">Temporal Trend Analytics (Phase 4B)</h3>
          <p className="card-subtitle">
            First-derivative rate of change, directional velocity, and observation dispersion
          </p>
        </div>
      </div>

      <div className="table-responsive">
        <table className="data-table">
          <thead>
            <tr>
              <th>Channel</th>
              <th>Trend Direction</th>
              <th>Rate of Change (/min)</th>
              <th>Obs. Count</th>
              <th>First Val</th>
              <th>Latest Val</th>
              <th>Absolute Shift</th>
            </tr>
          </thead>
          <tbody>
            {features.map((feat) => {
              if (!feat) return null;
              const dir = feat.trend_direction || 'STABLE';
              const badgeClass =
                dir === 'RISING' ? 'badge-danger' :
                dir === 'FALLING' ? 'badge-info' : 'badge-secondary';

              const icon = dir === 'RISING' ? '📈 ↑' : dir === 'FALLING' ? '📉 ↓' : '📊 →';
              const rate = feat.rate_of_change !== null ? feat.rate_of_change : 0;

              return (
                <tr key={feat.parameter}>
                  <td className="font-mono font-bold">{feat.parameter}</td>
                  <td>
                    <span className={`badge ${badgeClass}`}>
                      {icon} {dir}
                    </span>
                  </td>
                  <td className="font-mono">
                    <span className={rate > 0 ? 'text-danger' : rate < 0 ? 'text-info' : ''}>
                      {rate > 0 ? `+${rate.toFixed(4)}` : rate.toFixed(4)}
                    </span>
                  </td>
                  <td className="font-mono">{feat.sample_count}</td>
                  <td className="font-mono">{feat.first_value !== undefined ? feat.first_value.toFixed(2) : '-'}</td>
                  <td className="font-mono">{feat.latest_value !== undefined ? feat.latest_value.toFixed(2) : '-'}</td>
                  <td className="font-mono">
                    {feat.absolute_change > 0 ? `+${feat.absolute_change.toFixed(2)}` : feat.absolute_change.toFixed(2)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
