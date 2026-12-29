import type { SeverityLevel, TrendType } from '../types/dashboard';

/**
 * Format relative time (e.g. "2 min ago", "Just now")
 */
export function formatRelativeTime(dateOrString: Date | string | null | undefined): string {
  if (!dateOrString) return 'Just now';
  const date = typeof dateOrString === 'string' ? new Date(dateOrString) : dateOrString;
  const now = new Date();
  const diffSec = Math.floor((now.getTime() - date.getTime()) / 1000);

  if (diffSec < 15) return 'Just now';
  if (diffSec < 60) return `${diffSec}s ago`;
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `${diffMin} min ago`;
  const diffHours = Math.floor(diffMin / 60);
  if (diffHours < 24) return `${diffHours} hr ago`;
  return date.toLocaleDateString([], { month: 'short', day: 'numeric' });
}

/**
 * Format time of day (e.g. "10:42 AM")
 */
export function formatTimeOfDay(dateOrString: Date | string | null | undefined): string {
  if (!dateOrString) return '--:--';
  const date = typeof dateOrString === 'string' ? new Date(dateOrString) : dateOrString;
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

/**
 * Severity to color class
 */
export function getSeverityColor(severity: SeverityLevel): string {
  switch (severity) {
    case 'CRITICAL':
      return '#ef4444';
    case 'WARNING':
      return '#f59e0b';
    case 'NORMAL':
      return '#10b981';
    case 'MONITORING':
    default:
      return '#3b82f6';
  }
}

/**
 * Severity badge class
 */
export function getSeverityBadgeClass(severity: SeverityLevel): string {
  switch (severity) {
    case 'CRITICAL':
      return 'badge-critical';
    case 'WARNING':
      return 'badge-warning';
    case 'NORMAL':
      return 'badge-normal';
    case 'MONITORING':
    default:
      return 'badge-monitoring';
  }
}

/**
 * Trend arrow icon and label
 */
export function getTrendInfo(trend: TrendType | string): { arrow: string; label: string; class: string } {
  const norm = (trend || '').toUpperCase();
  if (norm.includes('RIS') || norm === 'RISING') {
    return { arrow: '↑', label: 'Rising', class: 'trend-rising' };
  }
  if (norm.includes('FALL') || norm === 'FALLING') {
    return { arrow: '↓', label: 'Falling', class: 'trend-falling' };
  }
  return { arrow: '→', label: 'Stable', class: 'trend-stable' };
}
