import React, { useState } from 'react';

export interface TrendDataPoint {
  timeLabel: string;
  value: number;
}

export interface SimpleTrendChartProps {
  data: TrendDataPoint[];
  color?: string;
  height?: number;
  unit?: string;
}

export const SimpleTrendChart: React.FC<SimpleTrendChartProps> = ({
  data,
  color = '#10b981',
  height = 130,
  unit = '%',
}) => {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);

  if (!data || data.length < 2) {
    return <div style={{ height, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>No trend data</div>;
  }

  const values = data.map((d) => d.value);
  const minVal = Math.min(...values);
  const maxVal = Math.max(...values);
  const range = maxVal - minVal === 0 ? 1 : maxVal - minVal;

  const width = 500;
  const paddingX = 20;
  const paddingY = 20;
  const innerW = width - paddingX * 2;
  const innerH = height - paddingY * 2;

  const points = data.map((d, i) => {
    const x = paddingX + (i / (data.length - 1)) * innerW;
    const y = height - paddingY - ((d.value - minVal) / range) * innerH;
    return { x, y, ...d };
  });

  const polylineStr = points.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ');
  const areaPath = `M ${points[0].x},${height - paddingY} ` +
    points.map((p) => `L ${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ') +
    ` L ${points[points.length - 1].x},${height - paddingY} Z`;

  return (
    <div style={{ position: 'relative', width: '100%' }}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        style={{ width: '100%', height: 'auto', overflow: 'visible', display: 'block' }}
      >
        <defs>
          <linearGradient id="trendGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity="0.2" />
            <stop offset="100%" stopColor={color} stopOpacity="0.0" />
          </linearGradient>
        </defs>

        {/* Subtle Horizontal gridlines */}
        <line
          x1={paddingX}
          y1={paddingY}
          x2={width - paddingX}
          y2={paddingY}
          stroke="var(--border-subtle)"
          strokeDasharray="3 3"
        />
        <line
          x1={paddingX}
          y1={height - paddingY}
          x2={width - paddingX}
          y2={height - paddingY}
          stroke="var(--border-subtle)"
        />

        {/* Gradient Area */}
        <path d={areaPath} fill="url(#trendGradient)" />

        {/* Trend Polyline */}
        <polyline
          fill="none"
          stroke={color}
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          points={polylineStr}
        />

        {/* Data points */}
        {points.map((p, i) => (
          <circle
            key={i}
            cx={p.x}
            cy={p.y}
            r={hoveredIdx === i ? 5 : i === points.length - 1 ? 4 : 2.5}
            fill={hoveredIdx === i ? '#ffffff' : color}
            stroke={color}
            strokeWidth={hoveredIdx === i ? 2.5 : 1}
            style={{ cursor: 'pointer', transition: 'all 0.15s ease' }}
            onMouseEnter={() => setHoveredIdx(i)}
            onMouseLeave={() => setHoveredIdx(null)}
          />
        ))}
      </svg>

      {/* Axis Time Labels */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          fontSize: '11px',
          color: 'var(--text-muted)',
          marginTop: '6px',
          padding: '0 4px',
        }}
      >
        <span>{data[0]?.timeLabel}</span>
        <span>{data[Math.floor(data.length / 2)]?.timeLabel}</span>
        <span style={{ fontWeight: 600, color: 'var(--text-secondary)' }}>
          {data[data.length - 1]?.timeLabel} (Now)
        </span>
      </div>

      {/* Hover Tooltip */}
      {hoveredIdx !== null && (
        <div
          style={{
            position: 'absolute',
            top: 0,
            left: '50%',
            transform: 'translateX(-50%)',
            backgroundColor: 'var(--text-primary)',
            color: 'var(--bg-card)',
            padding: '3px 8px',
            borderRadius: '4px',
            fontSize: '11px',
            fontWeight: 600,
            pointerEvents: 'none',
          }}
        >
          {data[hoveredIdx].timeLabel}: {data[hoveredIdx].value} {unit}
        </div>
      )}
    </div>
  );
};
