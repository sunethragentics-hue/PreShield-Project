import { apiFetch } from './client';
import type { DisasterProfile, DisasterType, Observation, PipelineResult } from './types';

/**
 * Fetch all supported disaster profiles from the backend.
 */
export async function fetchDisasterProfiles(): Promise<DisasterProfile[]> {
  // The backend wraps profiles in { profiles: [...] }
  const resp = await apiFetch<{ profiles: DisasterProfile[] }>('/api/v1/disasters/profiles');
  return resp.profiles;
}

/**
 * Run a quick-demo pipeline for a specific disaster type and return a full PipelineResult.
 * Uses deterministic synthetic observations — software prototype only.
 */
export async function runDisasterDemo(
  disasterType: DisasterType,
  siteId: string = 'demo-site-01',
  stepCount: number = 4,
): Promise<PipelineResult> {
  const params = new URLSearchParams({
    disaster_type: disasterType,
    site_id: siteId,
    step_count: String(stepCount),
  });
  return apiFetch<PipelineResult>(`/api/v1/disasters/quick-demo?${params.toString()}`, {
    method: 'POST',
  });
}

/**
 * Generate synthetic observations for a disaster type (for telemetry chart display).
 */
export async function fetchDisasterObservations(
  disasterType: DisasterType,
  siteId: string = 'demo-site-01',
  stepCount: number = 4,
): Promise<Observation[]> {
  const resp = await apiFetch<{ observations: Observation[] }>(
    `/api/v1/disasters/${disasterType.toLowerCase()}/simulate`,
    {
      method: 'POST',
      body: JSON.stringify({ site_id: siteId, step_count: stepCount }),
    },
  );
  return resp.observations ?? [];
}

/**
 * Execute PRE-SHIELD analytical pipeline on a batch of disaster observations.
 */
export async function evaluateDisasterPipeline(
  disasterType: DisasterType,
  siteId: string,
  observations: Observation[],
  previousState?: string | null,
): Promise<PipelineResult> {
  if (observations.length === 0) {
    return runDisasterDemo(disasterType, siteId, 1);
  }
  const startTime = observations[0]?.timestamp || new Date().toISOString();
  const endTime = observations[observations.length - 1]?.timestamp || new Date().toISOString();

  return apiFetch<PipelineResult>('/api/v1/disasters/evaluate', {
    method: 'POST',
    body: JSON.stringify({
      disaster_type: disasterType,
      site_id: siteId,
      observations,
      baselines: [],
      start_time: startTime,
      end_time: endTime,
      previous_state: previousState || null,
    }),
  });
}
