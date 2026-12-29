import { apiFetch } from './client';
import type { PipelineResult, PipelineEvaluateRequest } from './types';

/**
 * Retrieve the most recent analytical pipeline evaluation result.
 * If none has been run yet, the backend generates an initial baseline evaluation.
 */
export async function fetchLatestPipelineResult(): Promise<PipelineResult> {
  return apiFetch<PipelineResult>('/api/v1/pipeline/latest');
}

/**
 * Execute the end-to-end analytical pipeline on a custom batch of observations.
 */
export async function evaluatePipeline(request: PipelineEvaluateRequest): Promise<PipelineResult> {
  return apiFetch<PipelineResult>('/api/v1/pipeline/evaluate', {
    method: 'POST',
    body: JSON.stringify(request),
  });
}
