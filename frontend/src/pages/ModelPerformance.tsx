import { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle } from 'lucide-react';
import { api } from '../api';
import type { MetricsResponse } from '../types';

export function ModelPerformance() {
  const [metrics, setMetrics] = useState<MetricsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getMetrics()
      .then(setMetrics)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-24 rounded-xl bg-[#111827]" />
        <div className="h-64 rounded-xl bg-[#111827]" />
      </div>
    );
  }

  if (error || !metrics) {
    return (
      <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
        {error ?? 'Metrics not available.'}
      </div>
    );
  }

  const test = metrics.test;
  const cm = test.confusion_matrix;
  const maxCell = Math.max(1, ...cm.flat());

  const chartData = metrics.classes.map((cls) => ({
    name: cls,
    Precision: Number((test.per_class[cls].precision * 100).toFixed(2)),
    Recall: Number((test.per_class[cls].recall * 100).toFixed(2)),
    F1: Number((test.per_class[cls]['f1-score'] * 100).toFixed(2)),
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl sm:text-2xl font-semibold text-white tracking-tight">
          Model Performance
        </h1>
        <p className="text-xs sm:text-sm text-slate-400 mt-0.5">
          {metrics.model} · Best iteration {metrics.best_iteration} · Data source:{' '}
          <span className="text-amber-300 font-medium">{metrics.data_source}</span>
        </p>
      </div>

      <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/40 flex items-center gap-2.5 text-amber-200 text-xs">
        <AlertTriangle className="w-4 h-4 shrink-0 text-amber-400" />
        <span>
          {metrics.note} ({metrics.data_source_notice})
        </span>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="text-xs text-slate-400">Test Accuracy</div>
          <div className="mt-1 text-xl font-bold text-white tabular-nums">
            {(test.accuracy * 100).toFixed(2)}%
          </div>
        </div>
        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="text-xs text-slate-400">Macro F1</div>
          <div className="mt-1 text-xl font-bold text-cyan-400 tabular-nums">
            {test.macro_f1.toFixed(4)}
          </div>
        </div>
        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="text-xs text-slate-400">Weighted F1</div>
          <div className="mt-1 text-xl font-bold text-cyan-400 tabular-nums">
            {test.weighted_f1.toFixed(4)}
          </div>
        </div>
        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="text-xs text-slate-400">Benign FPR</div>
          <div className="mt-1 text-xl font-bold text-emerald-400 tabular-nums">
            {(test.benign_fpr * 100).toFixed(3)}%
          </div>
        </div>
        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90 col-span-2 sm:col-span-1">
          <div className="text-xs text-slate-400">Latency / 1k Flows</div>
          <div className="mt-1 text-xl font-bold text-white tabular-nums">
            {metrics.inference_latency_ms_per_1k_flows.toFixed(2)} ms
          </div>
        </div>
      </div>

      {/* Grouped Precision/Recall/F1 Chart */}
      <div className="p-5 rounded-xl bg-[#111827] border border-slate-800/90">
        <h2 className="text-sm font-medium text-slate-200 mb-4">
          Per-Class Precision, Recall & F1 (%)
        </h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
              <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} tickLine={false} />
              <YAxis
                domain={[90, 100]}
                stroke="#94a3b8"
                fontSize={11}
                tickLine={false}
                axisLine={false}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0f172a',
                  borderColor: '#334155',
                  color: '#f8fafc',
                  borderRadius: '8px',
                  fontSize: '12px',
                }}
              />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Bar dataKey="Precision" fill="#06b6d4" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Recall" fill="#10b981" radius={[4, 4, 0, 0]} />
              <Bar dataKey="F1" fill="#a855f7" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="p-5 rounded-xl bg-[#111827] border border-slate-800/90 overflow-x-auto">
          <h2 className="text-sm font-medium text-slate-200 mb-3">
            Per-Class Test Metrics
          </h2>
          <table className="w-full min-w-[440px] text-left text-xs">
            <thead className="text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2.5 pr-3">Class</th>
                <th className="py-2.5 pr-3">Precision</th>
                <th className="py-2.5 pr-3">Recall</th>
                <th className="py-2.5 pr-3">F1-Score</th>
                <th className="py-2.5">Support</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {metrics.classes.map((cls) => {
                const row = test.per_class[cls];
                return (
                  <tr key={cls} className="hover:bg-slate-800/40">
                    <td className="py-2.5 pr-3 font-medium text-white">{cls}</td>
                    <td className="py-2.5 pr-3 font-mono tabular-nums">
                      {row.precision.toFixed(4)}
                    </td>
                    <td className="py-2.5 pr-3 font-mono tabular-nums">
                      {row.recall.toFixed(4)}
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-cyan-300 tabular-nums">
                      {row['f1-score'].toFixed(4)}
                    </td>
                    <td className="py-2.5 font-mono text-slate-400 tabular-nums">
                      {row.support.toLocaleString()}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        <div className="p-5 rounded-xl bg-[#111827] border border-slate-800/90 overflow-x-auto">
          <h2 className="text-sm font-medium text-slate-200 mb-3">
            Confusion Matrix (Rows = True, Cols = Predicted)
          </h2>
          <table className="text-[11px] border-collapse">
            <thead>
              <tr>
                <th className="p-1.5 text-slate-500 text-left">True \ Pred</th>
                {metrics.classes.map((c) => (
                  <th key={c} className="p-1.5 text-slate-400 font-medium text-center">
                    {c}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {cm.map((rowVals, i) => (
                <tr key={metrics.classes[i]}>
                  <td className="p-1.5 font-medium text-slate-300 whitespace-nowrap">
                    {metrics.classes[i]}
                  </td>
                  {rowVals.map((val, j) => {
                    const alpha = Math.max(0.08, Math.sqrt(val / maxCell) * 0.85);
                    const isDiag = i === j;
                    return (
                      <td
                        key={j}
                        title={`True: ${metrics.classes[i]}, Pred: ${metrics.classes[j]} → ${val}`}
                        style={{
                          backgroundColor:
                            val > 0
                              ? `rgba(6, 182, 212, ${alpha.toFixed(2)})`
                              : 'rgba(9, 13, 22, 0.7)',
                        }}
                        className={`p-2 text-center font-mono text-white border min-w-[52px] tabular-nums ${
                          isDiag ? 'border-cyan-400/50 font-semibold' : 'border-slate-800/80'
                        }`}
                      >
                        {val}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
