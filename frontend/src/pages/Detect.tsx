import { useMemo, useState } from 'react';
import {
  Bar,
  BarChart,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Download, Sparkles, Upload, X } from 'lucide-react';
import { api } from '../api';
import { SeverityBadge } from '../components/SeverityBadge';
import type { ExplainResponse, PredictedRow, PredictResponse } from '../types';

type SortField = 'row_index' | 'predicted_attack' | 'confidence' | 'risk_score' | 'severity';

export function Detect() {
  const [data, setData] = useState<PredictResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);

  const [sortField, setSortField] = useState<SortField>('risk_score');
  const [sortAsc, setSortAsc] = useState(false);

  const [selectedRow, setSelectedRow] = useState<PredictedRow | null>(null);
  const [explain, setExplain] = useState<ExplainResponse | null>(null);
  const [explainLoading, setExplainLoading] = useState(false);
  const [explainError, setExplainError] = useState<string | null>(null);

  const handleFile = async (file: File) => {
    setLoading(true);
    setError(null);
    setSelectedRow(null);
    setExplain(null);
    try {
      const res = await api.predictCsv(file);
      setData(res);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Prediction failed');
    } finally {
      setLoading(false);
    }
  };

  const handleUseSample = async () => {
    setLoading(true);
    setError(null);
    setSelectedRow(null);
    setExplain(null);
    try {
      const res = await api.getSampleBatch('demo_flows_unlabeled.csv', 0, 500);
      setData({
        data_source: res.data_source,
        data_source_notice: res.data_source_notice,
        burst_factor: res.burst_factor,
        simulated_fnorm: res.simulated_fnorm,
        summary: res.summary,
        rows: res.rows,
      });
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load sample');
    } finally {
      setLoading(false);
    }
  };

  const openExplain = async (row: PredictedRow) => {
    setSelectedRow(row);
    setExplain(null);
    setExplainError(null);
    setExplainLoading(true);
    try {
      const res = await api.explainFeatures(row.features);
      setExplain(res);
    } catch (e: unknown) {
      setExplainError(e instanceof Error ? e.message : 'SHAP failed');
    } finally {
      setExplainLoading(false);
    }
  };

  const sortedRows = useMemo(() => {
    if (!data) return [];
    const copy = [...data.rows];
    copy.sort((a, b) => {
      const av = a[sortField];
      const bv = b[sortField];
      if (typeof av === 'number' && typeof bv === 'number') {
        return sortAsc ? av - bv : bv - av;
      }
      return sortAsc
        ? String(av).localeCompare(String(bv))
        : String(bv).localeCompare(String(av));
    });
    return copy;
  }, [data, sortField, sortAsc]);

  const toggleSort = (field: SortField) => {
    if (sortField === field) {
      setSortAsc(!sortAsc);
    } else {
      setSortField(field);
      setSortAsc(false);
    }
  };

  const exportCsv = () => {
    if (!data) return;
    const header = [
      'row_index',
      'destination_port',
      'predicted_attack',
      'confidence',
      'risk_score',
      'severity',
      'burst_factor',
    ];
    const lines = [
      header.join(','),
      ...sortedRows.map((r) =>
        [
          r.row_index,
          r.destination_port ?? '',
          r.predicted_attack,
          r.confidence,
          r.risk_score,
          r.severity,
          r.burst_factor,
        ].join(',')
      ),
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'ai_ntds_predictions.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  const shapChartData = useMemo(() => {
    if (!explain) return [];
    return [...explain.top_negative, ...explain.top_positive]
      .sort((a, b) => a.shap_value - b.shap_value)
      .map((c) => ({
        name: `${c.feature} (${c.value.toFixed(1)})`,
        shap_value: Number(c.shap_value.toFixed(4)),
      }));
  }, [explain]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-semibold text-white tracking-tight">
            Detect Flows
          </h1>
          <p className="text-xs sm:text-sm text-slate-400 mt-0.5">
            Upload a 20-feature CSV (max 50k rows) or run the 500-row sample. High/Critical
            rows are saved to incidents.db.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={handleUseSample}
            disabled={loading}
            className="px-3.5 py-2 rounded-lg text-xs font-medium bg-cyan-500 text-slate-950 hover:bg-cyan-400 disabled:opacity-50 cursor-pointer"
          >
            Use sample data (500 rows)
          </button>
          {data && (
            <button
              onClick={exportCsv}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-medium bg-[#111827] text-slate-200 border border-slate-700 hover:bg-slate-800 cursor-pointer"
            >
              <Download className="w-3.5 h-3.5" />
              Export CSV
            </button>
          )}
        </div>
      </div>

      {/* Dropzone */}
      <label
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          const f = e.dataTransfer.files?.[0];
          if (f) handleFile(f);
        }}
        className={`flex flex-col items-center justify-center p-6 sm:p-8 rounded-xl border-2 border-dashed cursor-pointer transition-colors text-center ${
          dragOver
            ? 'border-cyan-400 bg-cyan-500/10'
            : 'border-slate-700 bg-[#111827] hover:border-slate-500'
        }`}
      >
        <Upload className="w-7 h-7 text-cyan-400 mb-2" />
        <span className="text-sm font-medium text-slate-200">
          {loading ? 'Analyzing flows...' : 'Drop a CSV file here or click to browse'}
        </span>
        <span className="text-xs text-slate-500 mt-1">
          Requires the 20 CIC-IDS2017 flow feature columns
        </span>
        <input
          type="file"
          accept=".csv"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) handleFile(f);
          }}
        />
      </label>

      {error && (
        <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
          {error}
        </div>
      )}

      {data && (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
              <div className="text-xs text-slate-400">Total Flows</div>
              <div className="mt-1 text-xl font-bold text-white tabular-nums">
                {data.summary.total_flows.toLocaleString()}
              </div>
            </div>
            <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
              <div className="text-xs text-slate-400">Malicious Detected</div>
              <div className="mt-1 text-xl font-bold text-amber-300 tabular-nums">
                {data.summary.malicious_count.toLocaleString()}
              </div>
            </div>
            <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
              <div className="text-xs text-slate-400">Saved to DB</div>
              <div className="mt-1 text-xl font-bold text-orange-400 tabular-nums">
                {data.summary.saved_incidents.toLocaleString()}
              </div>
            </div>
            <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
              <div className="text-xs text-slate-400">Burst Factor</div>
              <div className="mt-1 text-sm font-semibold text-cyan-300">
                {data.burst_factor} (Fnorm={data.simulated_fnorm})
              </div>
            </div>
          </div>

          <div className="p-4 sm:p-5 rounded-xl bg-[#111827] border border-slate-800/90">
            <div className="text-xs text-slate-400 mb-3">
              Click any row to open its on-demand SHAP explanation drawer.
            </div>
            <div className="overflow-x-auto -mx-2 px-2">
              <table className="w-full min-w-[640px] text-left text-xs">
                <thead className="text-slate-400 border-b border-slate-800">
                  <tr>
                    <th
                      className="py-2.5 pr-4 cursor-pointer hover:text-white"
                      onClick={() => toggleSort('row_index')}
                    >
                      Row
                    </th>
                    <th className="py-2.5 pr-4">Dest Port</th>
                    <th
                      className="py-2.5 pr-4 cursor-pointer hover:text-white"
                      onClick={() => toggleSort('predicted_attack')}
                    >
                      Predicted Class
                    </th>
                    <th
                      className="py-2.5 pr-4 cursor-pointer hover:text-white"
                      onClick={() => toggleSort('confidence')}
                    >
                      Confidence
                    </th>
                    <th
                      className="py-2.5 pr-4 cursor-pointer hover:text-white"
                      onClick={() => toggleSort('risk_score')}
                    >
                      Risk Score
                    </th>
                    <th
                      className="py-2.5 pr-4 cursor-pointer hover:text-white"
                      onClick={() => toggleSort('severity')}
                    >
                      Severity
                    </th>
                    <th className="py-2.5">Explain</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {sortedRows.slice(0, 200).map((row) => (
                    <tr
                      key={row.row_index}
                      onClick={() => openExplain(row)}
                      className="hover:bg-slate-800/40 cursor-pointer"
                    >
                      <td className="py-2.5 pr-4 text-slate-400 font-mono">
                        #{row.row_index}
                      </td>
                      <td className="py-2.5 pr-4 text-slate-300 font-mono">
                        {row.destination_port ?? '—'}
                      </td>
                      <td className="py-2.5 pr-4 font-medium text-white">
                        {row.predicted_attack}
                      </td>
                      <td className="py-2.5 pr-4">
                        <div className="flex items-center gap-2">
                          <div className="w-16 h-1.5 rounded-full bg-slate-800 overflow-hidden">
                            <div
                              className="h-full bg-cyan-400"
                              style={{ width: `${Math.round(row.confidence * 100)}%` }}
                            />
                          </div>
                          <span className="tabular-nums">
                            {(row.confidence * 100).toFixed(1)}%
                          </span>
                        </div>
                      </td>
                      <td className="py-2.5 pr-4 font-mono text-slate-200 tabular-nums">
                        {row.risk_score.toFixed(2)}
                      </td>
                      <td className="py-2.5 pr-4">
                        <SeverityBadge severity={row.severity} />
                      </td>
                      <td className="py-2.5 text-cyan-400">
                        <Sparkles className="w-3.5 h-3.5 inline" />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {/* Responsive Explanation Drawer */}
      {selectedRow && (
        <div className="fixed inset-0 z-50 flex justify-end">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-xs"
            onClick={() => setSelectedRow(null)}
          />
          <div className="relative w-full sm:max-w-lg bg-[#111827] border-l border-slate-700 shadow-2xl p-5 sm:p-6 overflow-y-auto z-10">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div>
                <h2 className="text-base font-semibold text-white">
                  Row #{selectedRow.row_index} Explanation
                </h2>
                <p className="text-xs text-slate-400">
                  {selectedRow.predicted_attack} · Risk {selectedRow.risk_score.toFixed(2)}{' '}
                  ({selectedRow.severity}) · burst_factor: {selectedRow.burst_factor}
                </p>
              </div>
              <button
                onClick={() => setSelectedRow(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {explainLoading && (
              <div className="py-8 text-sm text-slate-400">Computing SHAP values...</div>
            )}
            {explainError && (
              <div className="mt-4 p-3 rounded-lg bg-red-500/10 text-red-300 text-xs">
                {explainError}
              </div>
            )}

            {explain && (
              <div className="mt-4 space-y-5">
                <div className="p-3.5 rounded-lg bg-[#090d16] border border-slate-800 text-xs text-slate-300 leading-relaxed">
                  Predicted <strong>{explain.predicted_class}</strong> with{' '}
                  <strong>{(selectedRow.confidence * 100).toFixed(1)}%</strong> confidence
                  (risk score {selectedRow.risk_score.toFixed(2)}, {selectedRow.severity}{' '}
                  severity, simulated burst factor).
                  {explain.top_positive[0] && (
                    <>
                      {' '}
                      Strongest feature pushing toward {explain.predicted_class}:{' '}
                      <strong>{explain.top_positive[0].feature}</strong> (value{' '}
                      {explain.top_positive[0].value.toFixed(2)}, SHAP +
                      {explain.top_positive[0].shap_value.toFixed(3)}).
                    </>
                  )}
                  {explain.top_negative[0] && (
                    <>
                      {' '}
                      Strongest opposing feature:{' '}
                      <strong>{explain.top_negative[0].feature}</strong> (value{' '}
                      {explain.top_negative[0].value.toFixed(2)}, SHAP{' '}
                      {explain.top_negative[0].shap_value.toFixed(3)}).
                    </>
                  )}
                </div>

                <div>
                  <h3 className="text-xs font-medium text-slate-300 mb-2">
                    SHAP Feature Contributions (Red = toward, Green = away)
                  </h3>
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={shapChartData} layout="vertical" margin={{ left: 10 }}>
                        <XAxis type="number" stroke="#94a3b8" fontSize={11} />
                        <YAxis
                          type="category"
                          dataKey="name"
                          stroke="#94a3b8"
                          fontSize={10}
                          width={150}
                        />
                        <ReferenceLine x={0} stroke="#64748b" />
                        <Tooltip
                          contentStyle={{
                            backgroundColor: '#0f172a',
                            borderColor: '#334155',
                            color: '#f8fafc',
                          }}
                        />
                        <Bar dataKey="shap_value">
                          {shapChartData.map((entry, idx) => (
                            <Cell
                              key={idx}
                              fill={entry.shap_value >= 0 ? '#f87171' : '#34d399'}
                            />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div>
                  <h3 className="text-xs font-medium text-slate-300 mb-2">
                    Class Probabilities
                  </h3>
                  <div className="space-y-1.5">
                    {Object.entries(selectedRow.class_probabilities)
                      .sort((a, b) => b[1] - a[1])
                      .map(([cls, prob]) => (
                        <div key={cls} className="flex items-center gap-2 text-xs">
                          <span className="w-24 text-slate-300">{cls}</span>
                          <div className="flex-1 h-2 rounded-full bg-slate-800 overflow-hidden">
                            <div
                              className="h-full bg-cyan-400"
                              style={{ width: `${Math.round(prob * 100)}%` }}
                            />
                          </div>
                          <span className="w-12 text-right font-mono text-slate-400 tabular-nums">
                            {(prob * 100).toFixed(1)}%
                          </span>
                        </div>
                      ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
