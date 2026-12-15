import { useEffect, useRef, useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertCircle, Pause, Play, RotateCcw } from 'lucide-react';
import { api } from '../api';
import { SeverityBadge } from '../components/SeverityBadge';
import type { PredictedRow, SampleInfo } from '../types';

export function SimulatedReplay() {
  const [samples, setSamples] = useState<SampleInfo[]>([]);
  const [selectedSample, setSelectedSample] = useState('');
  const [batchSize, setBatchSize] = useState(25);
  const [speedMs, setSpeedMs] = useState(500);

  const [running, setRunning] = useState(false);
  const [offset, setOffset] = useState(0);
  const [totalRows, setTotalRows] = useState(0);
  const [benignCount, setBenignCount] = useState(0);
  const [maliciousCount, setMaliciousCount] = useState(0);
  const [alertHistory, setAlertHistory] = useState<
    { batch: number; malicious: number; alerts: number }[]
  >([]);
  const [feed, setFeed] = useState<PredictedRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  const offsetRef = useRef(0);
  offsetRef.current = offset;

  useEffect(() => {
    api
      .getSamples()
      .then((res) => {
        setSamples(res.samples);
        if (res.samples.length > 0) {
          setSelectedSample(res.samples[0].name);
          setTotalRows(res.samples[0].row_count);
        }
      })
      .catch((e) => setError(e.message));
  }, []);

  const resetReplay = () => {
    setRunning(false);
    setOffset(0);
    offsetRef.current = 0;
    setBenignCount(0);
    setMaliciousCount(0);
    setAlertHistory([]);
    setFeed([]);
    setError(null);
  };

  useEffect(() => {
    if (!running || !selectedSample) return;

    let cancelled = false;
    const timer = setTimeout(async () => {
      try {
        const res = await api.getSampleBatch(
          selectedSample,
          offsetRef.current,
          batchSize
        );
        if (cancelled) return;

        setTotalRows(res.total_rows);
        setOffset((prev) => prev + res.rows.length);
        setBenignCount((prev) => prev + res.summary.benign_count);
        setMaliciousCount((prev) => prev + res.summary.malicious_count);

        const alertsInBatch = res.rows.filter(
          (r) => r.severity === 'High' || r.severity === 'Critical'
        );
        setAlertHistory((prev) => [
          ...prev.slice(-29),
          {
            batch: prev.length + 1,
            malicious: res.summary.malicious_count,
            alerts: alertsInBatch.length,
          },
        ]);
        if (alertsInBatch.length > 0) {
          setFeed((prev) => [...alertsInBatch.reverse(), ...prev].slice(0, 60));
        }

        if (!res.has_more || res.rows.length === 0) {
          setRunning(false);
        }
      } catch (e: unknown) {
        if (!cancelled) {
          setError(e instanceof Error ? e.message : 'Batch error');
          setRunning(false);
        }
      }
    }, speedMs);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [running, offset, selectedSample, batchSize, speedMs]);

  const progressPct = totalRows > 0 ? Math.round((offset / totalRows) * 100) : 0;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl sm:text-2xl font-semibold text-white tracking-tight">
          Simulated Replay
        </h1>
      </div>

      <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/40 flex items-center gap-2.5 text-amber-200 text-xs font-medium">
        <AlertCircle className="w-4 h-4 shrink-0 text-amber-400" />
        <span>
          Simulated replay of dataset records, not live traffic. Uses fixed simulated burst
          factor (Fnorm).
        </span>
      </div>

      {/* Controls */}
      <div className="p-5 rounded-xl bg-[#111827] border border-slate-800/90 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 items-end">
        <div>
          <label className="block text-xs text-slate-400 mb-1.5">Sample Dataset</label>
          <select
            value={selectedSample}
            onChange={(e) => {
              setSelectedSample(e.target.value);
              const found = samples.find((s) => s.name === e.target.value);
              setTotalRows(found?.row_count ?? 0);
              resetReplay();
            }}
            className="w-full px-3 py-2 rounded-lg bg-[#090d16] border border-slate-700 text-xs text-white"
          >
            {samples.map((s) => (
              <option key={s.name} value={s.name}>
                {s.name} ({s.row_count} rows)
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs text-slate-400 mb-1.5">
            Batch Size: <span className="text-slate-200">{batchSize}</span>
          </label>
          <input
            type="range"
            min={10}
            max={100}
            step={5}
            value={batchSize}
            onChange={(e) => setBatchSize(Number(e.target.value))}
            className="w-full accent-cyan-400"
          />
        </div>

        <div>
          <label className="block text-xs text-slate-400 mb-1.5">
            Interval: <span className="text-slate-200">{speedMs} ms</span>
          </label>
          <input
            type="range"
            min={200}
            max={2000}
            step={100}
            value={speedMs}
            onChange={(e) => setSpeedMs(Number(e.target.value))}
            className="w-full accent-cyan-400"
          />
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setRunning((r) => !r)}
            disabled={!selectedSample}
            className="flex-1 flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium bg-cyan-500 text-slate-950 hover:bg-cyan-400 disabled:opacity-50 cursor-pointer"
          >
            {running ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
            {running ? 'Pause' : 'Start'}
          </button>
          <button
            onClick={resetReplay}
            className="px-3 py-2 rounded-lg text-xs font-medium bg-slate-800 text-slate-200 border border-slate-700 hover:bg-slate-700 cursor-pointer"
            aria-label="Reset replay"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Progress Bar */}
      <div className="w-full h-1.5 rounded-full bg-slate-800 overflow-hidden">
        <div
          className="h-full bg-cyan-400 transition-all duration-300"
          style={{ width: `${progressPct}%` }}
        />
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-300 text-xs">
          {error}
        </div>
      )}

      {/* Live Counters */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="text-xs text-slate-400">Replayed Flows</div>
          <div className="mt-1 text-xl font-bold text-white tabular-nums">
            {offset.toLocaleString()} / {totalRows.toLocaleString()}
          </div>
        </div>
        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="text-xs text-slate-400">Benign</div>
          <div className="mt-1 text-xl font-bold text-emerald-400 tabular-nums">
            {benignCount.toLocaleString()}
          </div>
        </div>
        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="text-xs text-slate-400">Malicious</div>
          <div className="mt-1 text-xl font-bold text-amber-300 tabular-nums">
            {maliciousCount.toLocaleString()}
          </div>
        </div>
        <div className="p-4 rounded-xl bg-[#111827] border border-slate-800/90">
          <div className="text-xs text-slate-400">High / Critical Feed</div>
          <div className="mt-1 text-xl font-bold text-red-400 tabular-nums">
            {feed.length.toLocaleString()}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="p-5 rounded-xl bg-[#111827] border border-slate-800/90">
          <h2 className="text-sm font-medium text-slate-200 mb-3">
            Malicious Flows & High/Critical Alerts per Batch
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={alertHistory}>
                <defs>
                  <linearGradient id="gradMalicious" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#06b6d4" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="gradAlerts" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#ef4444" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                <XAxis dataKey="batch" stroke="#94a3b8" fontSize={11} tickLine={false} />
                <YAxis stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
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
                <Area
                  type="monotone"
                  dataKey="malicious"
                  name="Malicious"
                  stroke="#06b6d4"
                  fill="url(#gradMalicious)"
                  strokeWidth={2}
                />
                <Area
                  type="monotone"
                  dataKey="alerts"
                  name="High/Critical"
                  stroke="#ef4444"
                  fill="url(#gradAlerts)"
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="p-5 rounded-xl bg-[#111827] border border-slate-800/90 overflow-y-auto max-h-80">
          <h2 className="text-sm font-medium text-slate-200 mb-3">
            Live High/Critical Incident Feed
          </h2>
          {feed.length === 0 ? (
            <div className="py-12 text-center text-xs text-slate-500">
              Press Start to begin simulated replay.
            </div>
          ) : (
            <div className="space-y-2">
              {feed.map((item, i) => (
                <div
                  key={`${item.row_index}-${i}`}
                  className="p-2.5 rounded-lg bg-[#090d16]/80 border border-slate-800 flex items-center justify-between gap-2 text-xs"
                >
                  <div className="min-w-0">
                    <span className="font-medium text-white">{item.predicted_attack}</span>
                    <span className="text-slate-400 ml-2">
                      Port {item.destination_port ?? '—'} · Risk {item.risk_score.toFixed(1)}
                    </span>
                  </div>
                  <SeverityBadge severity={item.severity} />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
