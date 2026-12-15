export type Severity = 'Low' | 'Medium' | 'High' | 'Critical';

export interface HealthResponse {
  status: string;
  model_loaded: boolean;
  data_source: string;
  data_source_notice: string;
  version: string;
}

export interface PredictedRow {
  row_index: number;
  destination_port: number | null;
  predicted_attack: string;
  confidence: number;
  class_probabilities: Record<string, number>;
  risk_score: number;
  severity: Severity;
  simulated_burst: boolean;
  burst_factor: string;
  features: Record<string, number>;
}

export interface PredictSummary {
  total_flows: number;
  benign_count: number;
  malicious_count: number;
  by_attack: Record<string, number>;
  by_severity: Record<string, number>;
  saved_incidents: number;
}

export interface PredictResponse {
  data_source: string;
  data_source_notice: string;
  burst_factor: string;
  simulated_fnorm: number;
  summary: PredictSummary;
  rows: PredictedRow[];
}

export interface ShapContributor {
  feature: string;
  value: number;
  shap_value: number;
}

export interface ExplainResponse {
  predicted_class: string;
  base_value: number;
  top_positive: ShapContributor[];
  top_negative: ShapContributor[];
}

export interface Incident {
  incident_id: number;
  timestamp: string;
  source_ip: string | null;
  destination_ip: string | null;
  source_port: number | null;
  destination_port: number | null;
  predicted_attack: string;
  prediction_confidence: number;
  risk_score: number;
  severity: Severity;
  shap_explanation: string | null;
  incident_status: string;
}

export interface StatsResponse {
  data_source: string;
  data_source_notice: string;
  burst_factor: string;
  total_incidents: number;
  analyzed_flows: number;
  benign_flows: number;
  malicious_flows: number;
  by_attack: Record<string, number>;
  by_severity: Record<string, number>;
  recent_incidents: Incident[];
}

export interface PerClassMetrics {
  precision: number;
  recall: number;
  'f1-score': number;
  support: number;
}

export interface SplitMetrics {
  accuracy: number;
  macro_f1: number;
  weighted_f1: number;
  benign_fpr: number;
  benign_fp_count: number;
  benign_total: number;
  per_class: Record<string, PerClassMetrics>;
  confusion_matrix: number[][];
}

export interface MetricsResponse {
  model: string;
  data_source: string;
  data_source_notice: string;
  best_iteration: number;
  classes: string[];
  features: string[];
  split_sizes: { train: number; val: number; test: number };
  inference_latency_ms_per_1k_flows: number;
  validation: SplitMetrics;
  test: SplitMetrics;
  note: string;
}

export interface SampleInfo {
  name: string;
  row_count: number;
}

export interface BatchResponse {
  sample: string;
  offset: number;
  size: number;
  total_rows: number;
  has_more: boolean;
  data_source: string;
  data_source_notice: string;
  burst_factor: string;
  simulated_fnorm: number;
  summary: PredictSummary;
  rows: PredictedRow[];
}
