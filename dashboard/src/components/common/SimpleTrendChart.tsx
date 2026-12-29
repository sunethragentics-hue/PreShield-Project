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
  color = '#16a34a',
  height = 130,
  unit = '',
}) => {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);

  if (!data || data.length < 2) {
    return (
      <div style={{ height, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--sui-text-muted)', fontSize: 13 }}>
        No data yet
      </div>
    );
  }

  const values = data.map((d) => d.value);
  const minVal = Math.min(...values);
  const maxVal = Math.max(...values);
  const range = maxVal - minVal === 0 ? 1 : maxVal - minVal;

  const width = 500;
  const paddingX = 16;
  const paddingY = 18;
  const innerW = width - paddingX * 2;
  const innerH = height - paddingY * 2;

  const points = data.map((d, i) => ({
    x: paddingX + (i / (data.length - 1)) * innerW,
    y: height - paddingY - ((d.value - minVal) / range) * innerH,
    ...d,
  }));

  const polylineStr = points.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ');
  const areaPath =
    `M ${points[0].x},${height - paddingY} ` +
    points.map((p) => `L ${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ') +
    ` L ${points[points.length - 1].x},${height - paddingY} Z`;

  const gradId = `sui-grad-${color.replace('#', '')}`;

  return (
    <div style={{ position: 'relative', width: '100%' }}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        style={{ width: '100%', height: 'auto', overflow: 'visible', display: 'block' }}
      >
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity="0.24" />
            <stop offset="100%" stopColor={color} stopOpacity="0.0" />
          </linearGradient>
        </defs>

        <line x1={paddingX} y1={paddingY} x2={width - paddingX} y2={paddingY} stroke="var(--sui-border)" strokeDasharray="4 4" />
        <line x1={paddingX} y1={height - paddingY} x2={width - paddingX} y2={height - paddingY} stroke="var(--sui-border)" />

        <path d={areaPath} fill={`url(#${gradId})`} />

        <polyline
          fill="none"
          stroke={color}
          strokeWidth="3.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          points={polylineStr}
        />

        {points.map((p, i) => (
          <circle
            key={i}
            cx={p.x}
            cy={p.y}
            r={hoveredIdx === i ? 6 : i === points.length - 1 ? 5 : 3}
            fill={hoveredIdx === i ? 'var(--sui-surface)' : color}
            stroke={color}
            strokeWidth={hoveredIdx === i ? 3 : 1.5}
            style={{ cursor: 'pointer', transition: 'all 0.14s ease' }}
            onMouseEnter={() => setHoveredIdx(i)}
            onMouseLeave={() => setHoveredIdx(null)}
          />
        ))}
      </svg>

      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          fontSize: 12,
          color: 'var(--sui-text-muted)',
          marginTop: 6,
          padding: '0 4px',
        }}
      >
        <span>{data[0]?.timeLabel}</span>
        <span style={{ fontWeight: 700, color: 'var(--sui-text-soft)' }}>Now</span>
      </div>

      {hoveredIdx !== null && (
        <div
          style={{
            position: 'absolute',
            top: 0,
            left: '50%',
            transform: 'translateX(-50%)',
            background: 'var(--sui-text)',
            color: 'var(--sui-surface)',
            padding: '4px 10px',
            borderRadius: 999,
            fontSize: 12,
            fontWeight: 700,
            pointerEvents: 'none',
          }}
        >
          {data[hoveredIdx].timeLabel}: {data[hoveredIdx].value} {unit}
        </div>
      )}
    </div>
  );
};
