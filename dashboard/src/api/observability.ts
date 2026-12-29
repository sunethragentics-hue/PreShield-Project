import { apiFetch } from './client';
import type { PipelineRunTrace } from './types';

/**
 * Fetch list of recent pipeline execution run traces.
 */
export async function fetchRunTraces(limit: number = 20): Promise<PipelineRunTrace[]> {
  return apiFetch<PipelineRunTrace[]>(`/api/v1/observability/runs?limit=${limit}`);
}

/**
 * Fetch detailed audit run trace by run ID.
 */
export async function fetchRunTrace(runId: string): Promise<PipelineRunTrace> {
  return apiFetch<PipelineRunTrace>(`/api/v1/observability/runs/${runId}`);
}
