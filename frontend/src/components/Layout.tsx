import { useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  FileSearch,
  LayoutDashboard,
  Menu,
  PlayCircle,
  ShieldAlert,
  ShieldCheck,
  X,
} from 'lucide-react';
import type { HealthResponse } from '../types';

interface LayoutProps {
  health: HealthResponse | null;
  healthError: string | null;
}

const NAV_ITEMS = [
  { to: '/', label: 'Overview', icon: LayoutDashboard },
  { to: '/detect', label: 'Detect', icon: FileSearch },
  { to: '/replay', label: 'Simulated Replay', icon: PlayCircle },
  { to: '/incidents', label: 'Incidents', icon: ShieldAlert },
  { to: '/performance', label: 'Model Performance', icon: BarChart3 },
];

export function Layout({ health, healthError }: LayoutProps) {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const isSynthetic = health?.data_source === 'synthetic';

  const sidebarContent = (
    <div className="flex flex-col h-full bg-[#111827] border-r border-slate-800/90">
      <div className="h-16 px-5 flex items-center justify-between border-b border-slate-800/90">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center">
            <ShieldCheck className="w-5 h-5 text-cyan-400" />
          </div>
          <div>
            <div className="text-sm font-semibold tracking-wide text-slate-100">
              AI-NTDS
            </div>
            <div className="text-[11px] text-slate-400">SOC Intrusion Monitor</div>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setMobileNavOpen(false)}
          className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
          aria-label="Close navigation"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            onClick={() => setMobileNavOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-all ${
                isActive
                  ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/35 shadow-sm'
                  : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/60 border border-transparent'
              }`
            }
          >
            <Icon className="w-4 h-4 shrink-0" />
            <span className="truncate">{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="p-4 border-t border-slate-800/90 space-y-1">
        <div className="text-[11px] font-medium text-slate-400">
          60-30-10 SOC Theme
        </div>
        <div className="text-[11px] text-slate-500">
          Prototype · Simulated Burst Factor
        </div>
      </div>
    </div>
  );

  return (
    /* 60% Primary Canvas: #090d16 */
    <div className="min-h-screen flex bg-[#090d16] text-slate-100">
      {/* Desktop Sidebar (30% Secondary Surface: #111827) */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile / Tablet Slide-over Drawer */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-xs"
            onClick={() => setMobileNavOpen(false)}
          />
          <aside className="relative w-72 max-w-[85vw] h-full z-10">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Sticky Top Bar (30% Secondary Surface) */}
        <header className="sticky top-0 z-30 h-16 px-4 sm:px-6 bg-[#111827]/90 backdrop-blur-md border-b border-slate-800/90 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileNavOpen(true)}
              className="lg:hidden p-2 rounded-lg text-slate-300 hover:text-white hover:bg-slate-800 border border-slate-700/70"
              aria-label="Open navigation"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="flex items-center gap-2 text-xs text-slate-300 truncate">
              <Activity className="w-4 h-4 text-cyan-400 shrink-0" />
              <span className="font-medium truncate">LightGBM Multi-Class IDS</span>
            </div>
          </div>

          <div className="flex items-center gap-2 sm:gap-3 shrink-0">
            {isSynthetic && (
              <span className="px-2.5 py-1 rounded-full text-[11px] sm:text-xs font-medium bg-amber-500/15 text-amber-300 border border-amber-500/40">
                <span className="sm:hidden">Synthetic data</span>
                <span className="hidden sm:inline">
                  Synthetic demo data, not real network traffic
                </span>
              </span>
            )}
            <div
              className={`flex items-center gap-2 px-2.5 sm:px-3 py-1 rounded-full text-[11px] sm:text-xs font-medium border ${
                health?.model_loaded
                  ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                  : 'bg-red-500/10 text-red-300 border-red-500/30'
              }`}
            >
              <span
                className={`w-2 h-2 rounded-full shrink-0 ${
                  health?.model_loaded ? 'bg-emerald-400' : 'bg-red-400'
                }`}
              />
              <span className="truncate">
                {healthError
                  ? 'API Offline'
                  : health?.model_loaded
                  ? `API Healthy · ${health.data_source}`
                  : 'Model Not Loaded'}
              </span>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1600px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
