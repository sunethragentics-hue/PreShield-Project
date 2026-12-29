import React from 'react';
import type { PipelineRunTrace, AuditEvent } from '../api/types';

interface RunTraceAuditPanelProps {
  trace: PipelineRunTrace | null | undefined;
  recentTraces?: PipelineRunTrace[];
  onSelectTrace?: (runId: string) => void;
}

export const RunTraceAuditPanel: React.FC<RunTraceAuditPanelProps> = ({
  trace,
  recentTraces = [],
  onSelectTrace,
}) => {
  const auditEvents: AuditEvent[] = trace?.stage_events || [];

  return (
    <div className="card audit-panel-card">
      <div className="card-header">
        <div>
          <h3 className="card-title">Pipeline Observability &amp; Cryptographic Audit Logs (Phase 9)</h3>
          <p className="card-subtitle">
            Fine-grained execution event sequence, timing metrics, and immutable run trace audit log
          </p>
        </div>
        {trace && (
          <span className="badge badge-info font-mono">
            Run ID: {trace.run_id?.slice(0, 8)}...
          </span>
        )}
      </div>

      {/* Trace Overview Header */}
      {trace && (
        <div className="trace-summary-strip">
          <div className="trace-summary-item">
            <span className="summary-label">Site Identifier:</span>
            <span className="summary-val font-mono">{trace.site_id}</span>
          </div>
          <div className="trace-summary-item">
            <span className="summary-label">Execution Latency:</span>
            <span className="summary-val font-mono font-bold text-success">
              {trace.duration_ms?.toFixed(2) ?? '-'} ms
            </span>
          </div>
          <div className="trace-summary-item">
            <span className="summary-label">Run Status:</span>
            <span className="summary-val font-mono font-bold text-info">
              {trace.status || 'COMPLETED'}
            </span>
          </div>
          <div className="trace-summary-item">
            <span className="summary-label">Audit Events Count:</span>
            <span className="summary-val font-mono">
              {auditEvents.length > 0 ? `${auditEvents.length} events` : 'Synchronous Trace'}
            </span>
          </div>
        </div>
      )}

      {/* Event Sequence Table */}
      <div className="audit-events-section">
        <h4 className="events-title">Execution Audit Event Sequence</h4>
        {auditEvents.length === 0 ? (
          <p className="text-muted">
            {trace
              ? 'Stage execution completed synchronously without isolated error events.'
              : 'No run trace currently loaded.'}
          </p>
        ) : (
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Seq</th>
                  <th>Timestamp</th>
                  <th>Stage</th>
                  <th>Status</th>
                  <th>Duration (ms)</th>
                  <th>Context Details</th>
                </tr>
              </thead>
              <tbody>
                {auditEvents.map((evt: AuditEvent, idx: number) => (
                  <tr key={evt.event_id || idx}>
                    <td className="font-mono">#{idx + 1}</td>
                    <td className="font-mono">
                      {evt.started_at ? new Date(evt.started_at).toLocaleTimeString() : '-'}
                    </td>
                    <td className="font-mono font-bold">{evt.stage}</td>
                    <td>
                      <span className={`badge ${evt.status === 'FAILED' ? 'badge-danger' : 'badge-success'}`}>
                        {evt.status || 'OK'}
                      </span>
                    </td>
                    <td className="font-mono">
                      {evt.duration_ms !== null ? `${evt.duration_ms.toFixed(3)}ms` : '<0.01ms'}
                    </td>
                    <td className="font-mono text-xs">
                      {evt.message || `Input: ${evt.input_count ?? 0}, Output: ${evt.output_count ?? 0}`}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Historical Traces List if multiple exist */}
      {recentTraces.length > 0 && (
        <div className="recent-traces-section">
          <h4 className="events-title">Recent Run Trace History</h4>
          <div className="recent-traces-list">
            {recentTraces.slice(0, 5).map((t) => (
              <button
                key={t.run_id}
                className={`trace-item-btn ${trace?.run_id === t.run_id ? 'active' : ''}`}
                onClick={() => onSelectTrace && onSelectTrace(t.run_id)}
              >
                <span className="trace-id font-mono">ID: {t.run_id.slice(0, 8)}</span>
                <span className="trace-site font-mono">{t.site_id}</span>
                <span className="trace-dur font-mono">{t.duration_ms?.toFixed(1) ?? '0.0'}ms</span>
                <span className="trace-time font-mono">
                  {t.created_at ? new Date(t.created_at).toLocaleTimeString() : 'Recent'}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
