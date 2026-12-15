import { useEffect, useMemo, useState } from 'react';
import { api } from '../api';
import { SeverityBadge } from '../components/SeverityBadge';
import type { Incident } from '../types';

const STATUS_OPTIONS = ['Open', 'Investigating', 'Resolved', 'False Positive'];

export function Incidents() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [severityFilter, setSeverityFilter] = useState('');
  const [attackFilter, setAttackFilter] = useState('');
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<Incident | null>(null);

  const fetchIncidents = () => {
    setLoading(true);
    api
      .getIncidents({
        severity: severityFilter || undefined,
        attack: attackFilter || undefined,
        limit: 200,
      })
      .then((res) => setIncidents(res.incidents))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchIncidents();
  }, [severityFilter, attackFilter]);

  const handleStatusChange = async (id: number, status: string) => {
    try {
      await api.updateIncidentStatus(id, status);
      setIncidents((prev) =>
        prev.map((inc) =>
          inc.incident_id === id ? { ...inc, incident_status: status } : inc
        )
      );
      if (selected?.incident_id === id) {
        setSelected({ ...selected, incident_status: status });
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Status update failed');
    }
  };

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return incidents;
    return incidents.filter(
      (i) =>
        i.predicted_attack.toLowerCase().includes(q) ||
        String(i.incident_id).includes(q) ||
        String(i.destination_port ?? '').includes(q)
    );
  }, [incidents, search]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl sm:text-2xl font-semibold text-white tracking-tight">
          Incidents
        </h1>
        <p className="text-xs sm:text-sm text-slate-400 mt-0.5">
          Persisted High and Critical flows from incidents.db. Source/destination IPs are
          NULL (not present in CIC-IDS2017 CSVs).
        </p>
      </div>

      <div className="flex flex-col sm:flex-row flex-wrap gap-3">
        <input
          type="text"
          placeholder="Search ID, attack, or port..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="px-3.5 py-2 rounded-lg bg-[#111827] border border-slate-700 text-xs text-white w-full sm:w-60 focus:outline-none focus:border-cyan-500"
        />
        <div className="flex gap-3">
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="flex-1 sm:flex-none px-3.5 py-2 rounded-lg bg-[#111827] border border-slate-700 text-xs text-white"
          >
            <option value="">All Severities</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
          </select>
          <select
            value={attackFilter}
            onChange={(e) => setAttackFilter(e.target.value)}
            className="flex-1 sm:flex-none px-3.5 py-2 rounded-lg bg-[#111827] border border-slate-700 text-xs text-white"
          >
            <option value="">All Attacks</option>
            <option value="DoS">DoS</option>
            <option value="DDoS">DDoS</option>
            <option value="PortScan">PortScan</option>
            <option value="Brute Force">Brute Force</option>
            <option value="Web Attack">Web Attack</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-300 text-xs">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 p-4 sm:p-5 rounded-xl bg-[#111827] border border-slate-800/90 overflow-x-auto">
          {loading ? (
            <div className="py-10 text-center text-xs text-slate-400">
              Loading incidents...
            </div>
          ) : filtered.length === 0 ? (
            <div className="py-10 text-center text-xs text-slate-500">
              No matching incidents found.
            </div>
          ) : (
            <table className="w-full min-w-[560px] text-left text-xs">
              <thead className="text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2.5 pr-3">ID</th>
                  <th className="py-2.5 pr-3">Attack</th>
                  <th className="py-2.5 pr-3">Port</th>
                  <th className="py-2.5 pr-3">Risk</th>
                  <th className="py-2.5 pr-3">Severity</th>
                  <th className="py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {filtered.map((inc) => (
                  <tr
                    key={inc.incident_id}
                    onClick={() => setSelected(inc)}
                    className={`cursor-pointer hover:bg-slate-800/40 ${
                      selected?.incident_id === inc.incident_id ? 'bg-slate-800/70' : ''
                    }`}
                  >
                    <td className="py-2.5 pr-3 text-slate-400 font-mono">
                      #{inc.incident_id}
                    </td>
                    <td className="py-2.5 pr-3 font-medium text-white">
                      {inc.predicted_attack}
                    </td>
                    <td className="py-2.5 pr-3 text-slate-300 font-mono">
                      {inc.destination_port ?? '—'}
                    </td>
                    <td className="py-2.5 pr-3 font-mono tabular-nums">
                      {inc.risk_score.toFixed(1)}
                    </td>
                    <td className="py-2.5 pr-3">
                      <SeverityBadge severity={inc.severity} />
                    </td>
                    <td className="py-2.5" onClick={(e) => e.stopPropagation()}>
                      <select
                        value={inc.incident_status}
                        onChange={(e) =>
                          handleStatusChange(inc.incident_id, e.target.value)
                        }
                        className="px-2 py-1 rounded bg-[#090d16] border border-slate-700 text-xs text-slate-200"
                      >
                        {STATUS_OPTIONS.map((opt) => (
                          <option key={opt} value={opt}>
                            {opt}
                          </option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div className="p-5 rounded-xl bg-[#111827] border border-slate-800/90 h-fit">
          <h2 className="text-sm font-medium text-slate-200 mb-3">Incident Details</h2>
          {!selected ? (
            <div className="text-xs text-slate-500 py-8 text-center">
              Select an incident row to inspect details.
            </div>
          ) : (
            <dl className="space-y-3 text-xs">
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Incident ID</dt>
                <dd className="text-white font-mono">#{selected.incident_id}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Timestamp</dt>
                <dd className="text-slate-200 text-right break-all">{selected.timestamp}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Source IP</dt>
                <dd className="text-slate-500">{selected.source_ip ?? 'NULL (not in CSV)'}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Destination IP</dt>
                <dd className="text-slate-500">
                  {selected.destination_ip ?? 'NULL (not in CSV)'}
                </dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Destination Port</dt>
                <dd className="text-slate-200 font-mono">
                  {selected.destination_port ?? '—'}
                </dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Predicted Attack</dt>
                <dd className="text-white font-medium">{selected.predicted_attack}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Confidence</dt>
                <dd className="text-slate-200 tabular-nums">
                  {(selected.prediction_confidence * 100).toFixed(2)}%
                </dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Risk Score</dt>
                <dd className="text-slate-200 font-mono tabular-nums">
                  {selected.risk_score.toFixed(2)}
                </dd>
              </div>
              <div className="flex justify-between items-center gap-2">
                <dt className="text-slate-400">Severity</dt>
                <dd>
                  <SeverityBadge severity={selected.severity} />
                </dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Status</dt>
                <dd className="text-cyan-300 font-medium">{selected.incident_status}</dd>
              </div>
            </dl>
          )}
        </div>
      </div>
    </div>
  );
}
