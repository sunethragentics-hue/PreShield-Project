import { apiFetch } from './client';
import type { ScenarioInfo, ReplayResult } from './types';

/**
 * Fetch list of pre-configured synthetic scenario templates.
 */
export async function fetchScenarios(): Promise<ScenarioInfo[]> {
  return apiFetch<ScenarioInfo[]>('/api/v1/replay/scenarios');
}

/**
 * Run an end-to-end synthetic replay scenario.
 */
export async function runScenario(scenarioType: string, siteId: string = 'site-01'): Promise<ReplayResult> {
  return apiFetch<ReplayResult>('/api/v1/replay/run', {
    method: 'POST',
    body: JSON.stringify({
      scenario_type: scenarioType,
      site_id: siteId,
    }),
  });
}
