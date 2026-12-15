import type { Severity } from '../types';

const STYLES: Record<Severity, string> = {
  Critical: 'bg-red-500/15 text-red-400 border-red-500/40',
  High: 'bg-orange-500/15 text-orange-400 border-orange-500/40',
  Medium: 'bg-yellow-500/15 text-yellow-300 border-yellow-500/40',
  Low: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/40',
};

export function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border ${
        STYLES[severity] ?? STYLES.Low
      }`}
    >
      {severity}
    </span>
  );
}
