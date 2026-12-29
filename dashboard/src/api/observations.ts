import { apiFetch } from './client';
import type { Observation } from './types';

/**
 * Fetch raw canonical observation telemetry records.
 */
export async function fetchObservations(siteId?: string, limit: number = 50): Promise<Observation[]> {
  const query = new URLSearchParams();
  if (siteId) query.set('site_id', siteId);
  query.set('limit', limit.toString());
  return apiFetch<Observation[]>(`/api/v1/observations?${query.toString()}`);
}

/**
 * Ingest batch of canonical observations into the PRE-SHIELD database.
 */
export async function ingestObservationBatch(
  observations: Observation[]
): Promise<{ status: string; count: number; observation_ids: string[] }> {
  return apiFetch<{ status: string; count: number; observation_ids: string[] }>(
    '/api/v1/observations/batch',
    {
      method: 'POST',
      body: JSON.stringify({ observations }),
    }
  );
}

