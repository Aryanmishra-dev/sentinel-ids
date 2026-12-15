import type {
  BatchResponse,
  ExplainResponse,
  HealthResponse,
  Incident,
  MetricsResponse,
  PredictResponse,
  SampleInfo,
  StatsResponse,
} from './types';

const API_BASE = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '') ?? '';

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`, options);
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      if (err?.detail) detail = String(err.detail);
    } catch {
      // ignore json parse error
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getHealth: () => request<HealthResponse>('/api/health'),
  getMetrics: () => request<MetricsResponse>('/api/metrics'),
  getStats: () => request<StatsResponse>('/api/stats'),
  resetDemo: () =>
    request<{ status: string }>('/api/reset', { method: 'POST' }),
  getSamples: () =>
    request<{ data_source: string; data_source_notice: string; samples: SampleInfo[] }>(
      '/api/samples'
    ),
  getSampleBatch: (name: string, offset: number, size: number) =>
    request<BatchResponse>(
      `/api/samples/${encodeURIComponent(name)}/batch?offset=${offset}&size=${size}`
    ),
  predictCsv: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return request<PredictResponse>('/api/predict', {
      method: 'POST',
      body: form,
    });
  },
  explainFeatures: (features: Record<string, number>) =>
    request<ExplainResponse>('/api/explain', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ features }),
    }),
  getIncidents: (params: {
    severity?: string;
    attack?: string;
    status?: string;
    limit?: number;
    offset?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params.severity) qs.set('severity', params.severity);
    if (params.attack) qs.set('attack', params.attack);
    if (params.status) qs.set('status', params.status);
    if (params.limit) qs.set('limit', String(params.limit));
    if (params.offset) qs.set('offset', String(params.offset));
    return request<{ count: number; incidents: Incident[] }>(
      `/api/incidents?${qs.toString()}`
    );
  },
  updateIncidentStatus: (id: number, incident_status: string) =>
    request<{ incident_id: number; incident_status: string }>(
      `/api/incidents/${id}`,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ incident_status }),
      }
    ),
};
