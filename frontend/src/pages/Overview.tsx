import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  Activity,
  AlertTriangle,
  Crosshair,
  FileSearch,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Upload,
} from 'lucide-react';
import { api } from '../api';
import { SeverityBadge } from '../components/SeverityBadge';
import type { StatsResponse } from '../types';

const SEVERITY_COLORS: Record<string, string> = {
  Critical: '#ef4444',
  High: '#f97316',
  Medium: '#eab308',
  Low: '#10b981',
};

const ATTACK_COLORS: Record<string, string> = {
  DoS: '#ef4444',
  DDoS: '#f97316',
  'Brute Force': '#a855f7',
  'Web Attack': '#eab308',
  PortScan: '#06b6d4',
  BENIGN: '#10b981',
};

const TOOLTIP_STYLE = {
  backgroundColor: '#0f172a',
  borderColor: '#334155',
  color: '#f8fafc',
  borderRadius: '8px',
  fontSize: '12px',
};

export function Overview() {
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const loadStats = () => {
    api
      .getStats()
      .then((s) => {
        setStats(s);
        setError(null);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadStats();
  }, []);

  const handleUploadFile = async (file: File) => {
    setUploading(true);
    setError(null);
    setStatusMsg(null);
    try {
      const res = await api.predictCsv(file);
      setStatusMsg(
        `Analyzed ${res.summary.total_flows.toLocaleString()} flows from ${file.name} (${res.summary.saved_incidents.toLocaleString()} High/Critical alerts saved).`
      );
      loadStats();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const handleUseSample = async () => {
    setUploading(true);
    setError(null);
    setStatusMsg(null);
    try {
      const res = await api.getSampleBatch('demo_flows_unlabeled.csv', 0, 500);
      setStatusMsg(
        `Analyzed ${res.summary.total_flows.toLocaleString()} sample flows (${res.summary.saved_incidents.toLocaleString()} High/Critical alerts saved).`
      );
      loadStats();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Sample load failed');
    } finally {
      setUploading(false);
    }
  };

  const handleReset = async () => {
    setResetting(true);
    setStatusMsg(null);
    try {
      await api.resetDemo();
      loadStats();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Reset failed');
    } finally {
      setResetting(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-24 rounded-xl bg-[#111827]" />
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-24 rounded-xl bg-[#111827]" />
          ))}
        </div>
      </div>
    );
  }

  const analyzedFlows = stats?.analyzed_flows ?? 0;
  const benignFlows = stats?.benign_flows ?? 0;
  const maliciousFlows = stats?.malicious_flows ?? 0;
  const criticalCount = stats?.by_severity?.Critical ?? 0;
  const highCount = stats?.by_severity?.High ?? 0;
  const totalIncidents = stats?.total_incidents ?? 0;
  const maliciousRate =
    analyzedFlows > 0 ? (maliciousFlows / analyzedFlows) * 100 : 0;

  const attackData = Object.entries(stats?.by_attack ?? {})
    .map(([name, count]) => ({ name, count }))
    .sort((a, b) => b.count - a.count);

  const severityData = Object.entries(stats?.by_severity ?? {}).map(([name, value]) => ({
    name,
    value,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-semibold text-white tracking-tight">
            Security Overview
          </h1>
          <p className="text-xs sm:text-sm text-slate-400 mt-0.5">
            Upload a flow CSV to populate the dashboard · Burst factor:{' '}
            <span className="text-cyan-400 font-medium">
              {stats?.burst_factor ?? 'simulated'}
            </span>
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={handleReset}
            disabled={resetting || uploading}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-medium bg-[#111827] text-slate-300 border border-slate-700 hover:bg-slate-800 disabled:opacity-50 cursor-pointer"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Reset to 0
          </button>
          <Link
            to="/detect"
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-medium bg-[#111827] text-cyan-300 border border-cyan-500/40 hover:bg-cyan-500/10"
          >
            <FileSearch className="w-3.5 h-3.5" />
            Row Inspector & SHAP
          </Link>
        </div>
      </div>

      {/* Inline Upload & Sample Bar on the Same Page */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          const f = e.dataTransfer.files?.[0];
          if (f) handleUploadFile(f);
        }}
        className={`p-4 sm:p-5 rounded-xl border transition-colors flex flex-col md:flex-row md:items-center justify-between gap-4 ${
          dragOver
            ? 'border-cyan-400 bg-cyan-500/10'
            : 'border-slate-800/90 bg-[#111827]'
        }`}
      >
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center shrink-0">
            <Upload className="w-5 h-5 text-cyan-400" />
          </div>
          <div>
            <div className="text-sm font-medium text-white">
              {uploading
                ? 'Running LightGBM inference...'
                : 'Upload Network Flow CSV'}
            </div>
            <div className="text-xs text-slate-400">
              Drag & drop a 20-feature CSV here, browse a file, or load the 500-row sample.
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 shrink-0">
          <label className="px-4 py-2 rounded-lg text-xs font-medium bg-cyan-500 text-slate-950 hover:bg-cyan-400 cursor-pointer">
            {uploading ? 'Processing...' : 'Upload CSV'}
            <input
              type="file"
              accept=".csv"
              disabled={uploading}
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleUploadFile(f);
                e.target.value = '';
              }}
            />
          </label>
          <button
            onClick={handleUseSample}
            disabled={uploading}
            className="px-4 py-2 rounded-lg text-xs font-medium bg-[#090d16] text-cyan-300 border border-cyan-500/40 hover:bg-cyan-500/10 disabled:opacity-50 cursor-pointer"
          >
            Use Sample CSV (500 rows)
          </button>
        </div>
      </div>

      {statusMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs">
          {statusMsg}
        </div>
      )}

      {error && (
        <div className="p-3.5 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-xs">
          {error}
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Analyzed Flows</span>
            <Activity className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-white tabular-nums">
            {analyzedFlows.toLocaleString()}
          </div>
        </div>

        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Benign Flows</span>
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-emerald-400 tabular-nums">
            {benignFlows.toLocaleString()}
          </div>
        </div>

        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Malicious Flows</span>
            <AlertTriangle className="w-4 h-4 text-amber-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-amber-300 tabular-nums">
            {maliciousFlows.toLocaleString()}
          </div>
        </div>

        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Critical Alerts</span>
            <ShieldAlert className="w-4 h-4 text-red-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-red-400 tabular-nums">
            {criticalCount.toLocaleString()}
          </div>
        </div>

        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>High Alerts</span>
            <ShieldAlert className="w-4 h-4 text-orange-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-orange-400 tabular-nums">
            {highCount.toLocaleString()}
          </div>
        </div>

        <div className="p-4 rounded-xl bg-[#111827] border border-cyan-500/35">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Malicious Rate</span>
            <Crosshair className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-cyan-400 tabular-nums">
            {maliciousRate.toFixed(1)}%
          </div>
        </div>
      </div>

      {/* Primary Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="p-5 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-medium text-slate-200">
                Incidents by Attack Category
              </h2>
              <p className="text-[11px] text-slate-400">
                Persisted High & Critical alerts in incidents.db
              </p>
            </div>
            <span className="text-xs font-mono text-cyan-300 tabular-nums">
              {totalIncidents.toLocaleString()} total
            </span>
          </div>
          {attackData.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-sm text-slate-500">
              Upload a CSV or click &ldquo;Use Sample CSV&rdquo; above to see attack breakdown.
            </div>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={attackData} margin={{ top: 18, right: 8, left: 0, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                  <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} tickLine={false} />
                  <YAxis stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                  <Tooltip
                    contentStyle={TOOLTIP_STYLE}
                    cursor={{ fill: 'rgba(148,163,184,0.08)' }}
                  />
                  <Bar dataKey="count" radius={[6, 6, 0, 0]} maxBarSize={56}>
                    {attackData.map((entry) => (
                      <Cell
                        key={entry.name}
                        fill={ATTACK_COLORS[entry.name] ?? '#06b6d4'}
                      />
                    ))}
                    <LabelList
                      dataKey="count"
                      position="top"
                      fill="#cbd5e1"
                      fontSize={11}
                    />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="p-5 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="mb-4">
            <h2 className="text-sm font-medium text-slate-200">Severity Distribution</h2>
            <p className="text-[11px] text-slate-400">
              Share of persisted High vs Critical alerts
            </p>
          </div>
          {severityData.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-sm text-slate-500">
              0 alerts recorded.
            </div>
          ) : (
            <div className="flex flex-col sm:flex-row items-center gap-6">
              <div className="relative h-56 w-full sm:w-56 shrink-0">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={severityData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={60}
                      outerRadius={86}
                      paddingAngle={4}
                      stroke="none"
                    >
                      {severityData.map((entry) => (
                        <Cell
                          key={entry.name}
                          fill={SEVERITY_COLORS[entry.name] ?? '#64748b'}
                        />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={TOOLTIP_STYLE} />
                  </PieChart>
                </ResponsiveContainer>
                <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                  <span className="text-2xl font-bold text-white tabular-nums">
                    {totalIncidents.toLocaleString()}
                  </span>
                  <span className="text-[11px] text-slate-400">Alerts</span>
                </div>
              </div>

              <div className="flex-1 w-full space-y-3">
                {severityData.map((entry) => {
                  const pct =
                    totalIncidents > 0 ? (entry.value / totalIncidents) * 100 : 0;
                  const color = SEVERITY_COLORS[entry.name] ?? '#64748b';
                  return (
                    <div
                      key={entry.name}
                      className="p-3 rounded-lg bg-[#090d16]/75 border border-slate-800/80 space-y-1.5"
                    >
                      <div className="flex items-center justify-between text-xs">
                        <div className="flex items-center gap-2">
                          <span
                            className="w-2.5 h-2.5 rounded-full"
                            style={{ backgroundColor: color }}
                          />
                          <span className="font-medium text-slate-200">{entry.name}</span>
                        </div>
                        <span className="font-mono text-slate-300 tabular-nums">
                          {entry.value.toLocaleString()} ({pct.toFixed(1)}%)
                        </span>
                      </div>
                      <div className="w-full h-1.5 rounded-full bg-slate-800 overflow-hidden">
                        <div
                          className="h-full rounded-full"
                          style={{ width: `${pct}%`, backgroundColor: color }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Recent Incidents Table */}
      <div className="p-5 rounded-xl bg-[#111827] border border-slate-800/90">
        <h2 className="text-sm font-medium text-slate-200 mb-3">Recent Incidents</h2>
        {!stats?.recent_incidents?.length ? (
          <div className="py-8 text-center text-sm text-slate-500">
            No incidents logged yet. Upload a CSV above to populate the dashboard.
          </div>
        ) : (
          <div className="overflow-x-auto -mx-2 px-2">
            <table className="w-full min-w-[640px] text-left text-xs">
              <thead className="text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2.5 pr-4">ID</th>
                  <th className="py-2.5 pr-4">Attack</th>
                  <th className="py-2.5 pr-4">Dest Port</th>
                  <th className="py-2.5 pr-4">Confidence</th>
                  <th className="py-2.5 pr-4">Risk</th>
                  <th className="py-2.5 pr-4">Severity</th>
                  <th className="py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {stats.recent_incidents.map((inc) => (
                  <tr key={inc.incident_id} className="hover:bg-slate-800/40">
                    <td className="py-2.5 pr-4 text-slate-400 font-mono">
                      #{inc.incident_id}
                    </td>
                    <td className="py-2.5 pr-4 font-medium text-white">
                      {inc.predicted_attack}
                    </td>
                    <td className="py-2.5 pr-4 text-slate-300 font-mono">
                      {inc.destination_port ?? '—'}
                    </td>
                    <td className="py-2.5 pr-4 text-slate-300 tabular-nums">
                      {(inc.prediction_confidence * 100).toFixed(1)}%
                    </td>
                    <td className="py-2.5 pr-4 text-slate-200 font-mono tabular-nums">
                      {inc.risk_score.toFixed(1)}
                    </td>
                    <td className="py-2.5 pr-4">
                      <SeverityBadge severity={inc.severity} />
                    </td>
                    <td className="py-2.5 text-slate-300">{inc.incident_status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
