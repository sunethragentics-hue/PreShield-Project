import React from 'react';
import type { Observation, ParameterType } from '../api/types';

interface TelemetryChartProps {
  parameter: ParameterType;
  title: string;
  unit: string;
  color: string;
  observations: Observation[];
  baselineMean?: number;
  baselineStd?: number;
  height?: number;
}

export const TelemetryChart: React.FC<TelemetryChartProps> = ({
  parameter,
  title,
  unit,
  color,
  observations,
  baselineMean,
  baselineStd,
  height = 160,
}) => {
  // Filter observations for this parameter and sort ascending by timestamp
  const points = observations
    .filter((o) => o.parameter === parameter)
    .sort((a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime());

  const width = 450;
  const padding = { top: 20, right: 25, bottom: 25, left: 45 };
  const innerWidth = width - padding.left - padding.right;
  const innerHeight = height - padding.top - padding.bottom;

  if (points.length < 2) {
    return (
      <div className="telemetry-chart-empty" style={{ height }}>
        <p className="text-muted">Awaiting telemetry time-series for {title}...</p>
      </div>
    );
  }

  // Calculate min/max for scale
  const values = points.map((p) => p.value);
  if (baselineMean !== undefined) {
    values.push(baselineMean);
    if (baselineStd !== undefined) {
      values.push(baselineMean + baselineStd * 2);
      values.push(Math.max(0, baselineMean - baselineStd * 2));
    }
  }

  const rawMin = Math.min(...values);
  const rawMax = Math.max(...values);
  const buffer = (rawMax - rawMin) * 0.15 || 1.0;
  const minY = Math.max(0, rawMin - buffer);
  const maxY = rawMax + buffer;

  const getX = (index: number) => padding.left + (index / (points.length - 1)) * innerWidth;
  const getY = (val: number) => padding.top + innerHeight - ((val - minY) / (maxY - minY)) * innerHeight;

  // Generate SVG path
  const pathD = points
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${getX(i).toFixed(1)} ${getY(p.value).toFixed(1)}`)
    .join(' ');

  // Generate Area path
  const areaD = `${pathD} L ${getX(points.length - 1)} ${height - padding.bottom} L ${getX(0)} ${height - padding.bottom} Z`;

  // Baseline lines
  const meanY = baselineMean !== undefined ? getY(baselineMean) : null;
  const upperThresholdY = (baselineMean !== undefined && baselineStd !== undefined) ? getY(baselineMean + baselineStd * 2) : null;

  return (
    <div className="telemetry-chart-card">
      <div className="chart-header">
        <span className="chart-title">{title}</span>
        <span className="chart-unit font-mono">({unit})</span>
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="telemetry-svg-chart"
        preserveAspectRatio="none"
      >
        <defs>
          <linearGradient id={`grad-${parameter}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity="0.35" />
            <stop offset="100%" stopColor={color} stopOpacity="0.0" />
          </linearGradient>
        </defs>

        {/* Grid lines */}
        <line
          x1={padding.left}
          y1={padding.top}
          x2={width - padding.right}
          y2={padding.top}
          stroke="var(--border-subtle)"
          strokeDasharray="3 3"
        />
        <line
          x1={padding.left}
          y1={padding.top + innerHeight / 2}
          x2={width - padding.right}
          y2={padding.top + innerHeight / 2}
          stroke="var(--border-subtle)"
          strokeDasharray="3 3"
        />
        <line
          x1={padding.left}
          y1={height - padding.bottom}
          x2={width - padding.right}
          y2={height - padding.bottom}
          stroke="var(--border-subtle)"
        />

        {/* Area fill */}
        <path d={areaD} fill={`url(#grad-${parameter})`} />

        {/* 2-sigma threshold reference line if available */}
        {upperThresholdY !== null && upperThresholdY >= padding.top && upperThresholdY <= height - padding.bottom && (
          <g>
            <line
              x1={padding.left}
              y1={upperThresholdY}
              x2={width - padding.right}
              y2={upperThresholdY}
              stroke="var(--accent-danger)"
              strokeDasharray="4 4"
              strokeWidth="1"
            />
            <text
              x={width - padding.right - 4}
              y={upperThresholdY - 4}
              fill="var(--accent-danger)"
              fontSize="9"
              textAnchor="end"
              className="chart-axis-text"
            >
              +2σ Threshold
            </text>
          </g>
        )}

        {/* Baseline Mean dashed line */}
        {meanY !== null && baselineMean !== undefined && meanY >= padding.top && meanY <= height - padding.bottom && (
          <g>
            <line
              x1={padding.left}
              y1={meanY}
              x2={width - padding.right}
              y2={meanY}
              stroke="var(--accent-info)"
              strokeDasharray="2 2"
              strokeWidth="1.2"
            />
            <text
              x={width - padding.right - 4}
              y={meanY - 3}
              fill="var(--accent-info)"
              fontSize="9"
              textAnchor="end"
              className="chart-axis-text"
            >
              Baseline Mean ({baselineMean.toFixed(1)})
            </text>
          </g>
        )}

        {/* Main data curve */}
        <path
          d={pathD}
          fill="none"
          stroke={color}
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* Data points */}
        {points.map((p, i) => (
          <circle
            key={p.observation_id || i}
            cx={getX(i)}
            cy={getY(p.value)}
            r={i === points.length - 1 ? 4.5 : 2.5}
            fill={i === points.length - 1 ? '#ffffff' : color}
            stroke={color}
            strokeWidth="1.5"
          >
            <title>{`${new Date(p.timestamp).toLocaleTimeString()}: ${p.value} ${unit}`}</title>
          </circle>
        ))}

        {/* Axis labels */}
        <text
          x={padding.left - 6}
          y={padding.top + 8}
          fill="var(--text-muted)"
          fontSize="9"
          textAnchor="end"
        >
          {maxY.toFixed(1)}
        </text>
        <text
          x={padding.left - 6}
          y={height - padding.bottom}
          fill="var(--text-muted)"
          fontSize="9"
          textAnchor="end"
        >
          {minY.toFixed(1)}
        </text>
      </svg>

      <div className="chart-footer">
        <span className="chart-footer-stat">
          Latest: <strong>{points[points.length - 1].value.toFixed(2)} {unit}</strong>
        </span>
        <span className="chart-footer-stat">
          {points.length} sample points
        </span>
      </div>
    </div>
  );
};
