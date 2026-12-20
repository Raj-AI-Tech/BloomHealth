import React, { useEffect, useRef, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import {
  Activity,
  BedDouble,
  BellRing,
  Cpu,
  FileBarChart2,
  Flame,
  LayoutDashboard,
  LogIn,
  LogOut,
  Menu,
  PackageCheck,
  Settings,
  TrendingUp,
  Users,
  X,
} from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import {
  clearDemoAuth,
  fetchDashboard,
  getStoredUser,
  loginDemoAdmin,
} from '../services/apiClient';
import { SyntheticBanner } from '../components/common/UIPrimitives';

const NAV_ITEMS = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/forecasts', label: 'Admission Forecasts', icon: TrendingUp },
  { to: '/beds', label: 'Bed Management', icon: BedDouble },
  { to: '/staff', label: 'Staff Intelligence', icon: Users },
  { to: '/inventory', label: 'Inventory Intelligence', icon: PackageCheck },
  { to: '/optimization', label: 'Resource Optimization', icon: Cpu },
  { to: '/simulator', label: 'Crisis Simulator', icon: Flame },
  { to: '/alerts', label: 'Alerts & Recommendations', icon: BellRing },
  { to: '/reports', label: 'Reports', icon: FileBarChart2 },
  { to: '/settings', label: 'System Settings', icon: Settings },
];

export default function AppShell() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [loginOpen, setLoginOpen] = useState(false);
  const [email, setEmail] = useState('admin@bloomhealth.demo');
  const [password, setPassword] = useState('bloomhealth-demo');
  const [authError, setAuthError] = useState('');
  const [user, setUser] = useState(() => getStoredUser());
  const location = useLocation();
  const loginDialogRef = useRef<HTMLDialogElement>(null);

  const { data: dash } = useQuery({
    queryKey: ['dashboard-shell-badge'],
    queryFn: fetchDashboard,
    staleTime: 30000,
  });

  useEffect(() => {
    setMobileMenuOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    const dlg = loginDialogRef.current;
    if (!dlg) return;
    if (loginOpen && !dlg.open) dlg.showModal();
    else if (!loginOpen && dlg.open) dlg.close();
  }, [loginOpen]);

  async function handleDemoLogin(e: React.FormEvent) {
    e.preventDefault();
    setAuthError('');
    try {
      const res = await loginDemoAdmin(email, password);
      setUser(res.user);
      setLoginOpen(false);
    } catch {
      setAuthError('Invalid demo credentials. Try admin@bloomhealth.demo / bloomhealth-demo.');
    }
  }

  function handleLogout() {
    clearDemoAuth();
    setUser(null);
  }

  const activeAlerts = dash?.kpis.active_alerts_count ?? 0;

  return (
    <div className="min-h-screen flex flex-col bg-canvas-soft text-ink overflow-x-clip">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      {/* Top Header Bar */}
      <header className="sticky top-0 z-30 bg-canvas border-b border-[#d5dad2] px-3 sm:px-4 lg:px-6 py-2.5 sm:py-3">
        <div className="max-w-[1600px] mx-auto flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 sm:gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
              aria-expanded={mobileMenuOpen}
              className="lg:hidden p-2 rounded-full bg-canvas-soft text-ink hover:bg-[#dce1d9] shrink-0"
            >
              {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>

            <Link to="/" className="flex items-center gap-2 min-w-0">
              <span className="w-8 h-8 sm:w-9 sm:h-9 rounded-xl sm:rounded-2xl bg-brand-primary flex items-center justify-center text-ink font-black text-lg shrink-0">
                <Activity className="w-4 h-4 sm:w-5 sm:h-5 stroke-[2.5]" aria-hidden="true" />
              </span>
              <div className="min-w-0">
                <span className="text-base sm:text-lg font-black tracking-tight text-ink block leading-none truncate">
                  BloomHealth
                </span>
                <span className="text-[11px] font-medium text-ink-mute hidden sm:block">
                  Predictive Hospital Intelligence
                </span>
              </div>
            </Link>
          </div>

          <div className="flex items-center gap-1.5 sm:gap-3 shrink-0">
            <Link
              to="/simulator"
              className="hidden sm:inline-flex items-center gap-1.5 px-4 py-2 rounded-3xl bg-brand-primary text-ink text-xs font-bold hover:bg-brand-active transition-colors"
            >
              <Flame className="w-3.5 h-3.5" aria-hidden="true" />
              Crisis Simulator
            </Link>

            <Link
              to="/alerts"
              aria-label={`Alerts (${activeAlerts} active)`}
              className="inline-flex items-center gap-1 sm:gap-1.5 px-2.5 sm:px-3.5 py-1.5 sm:py-2 rounded-3xl bg-canvas-soft text-ink text-xs font-semibold hover:bg-[#dce1d9]"
            >
              <BellRing className="w-4 h-4 shrink-0" aria-hidden="true" />
              <span className="hidden md:inline">Alerts</span>
              <span className="px-1.5 sm:px-2 py-0.5 rounded-full bg-ink text-brand-primary text-[11px] font-bold tabular-nums">
                {activeAlerts}
              </span>
            </Link>

            {user ? (
              <div className="flex items-center gap-1.5 sm:gap-2 bg-canvas-soft px-2 sm:px-3 py-1 sm:py-1.5 rounded-3xl border border-[#d5dad2]">
                <span className="w-7 h-7 rounded-full bg-ink text-brand-primary text-xs font-bold flex items-center justify-center shrink-0">
                  EV
                </span>
                <div className="hidden md:block text-left leading-tight">
                  <div className="text-xs font-semibold text-ink">{user.full_name}</div>
                  <div className="text-[10px] text-ink-mute">{user.role}</div>
                </div>
                <button
                  type="button"
                  onClick={handleLogout}
                  aria-label="Sign out demo administrator"
                  className="p-1.5 rounded-full hover:bg-canvas text-ink-body"
                >
                  <LogOut className="w-3.5 h-3.5" />
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setLoginOpen(true)}
                className="inline-flex items-center gap-1.5 px-2.5 sm:px-3.5 py-1.5 sm:py-2 rounded-3xl border border-ink bg-canvas text-ink text-xs font-semibold hover:bg-canvas-soft whitespace-nowrap"
              >
                <LogIn className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                <span className="sm:hidden">Sign In</span>
                <span className="hidden sm:inline">Admin Sign In</span>
              </button>
            )}
          </div>
        </div>
      </header>

      {/* Main Workspace */}
      <div className="flex-1 max-w-[1600px] w-full mx-auto flex gap-6 px-3 sm:px-4 lg:px-6 py-4 sm:py-5">
        {/* Desktop Sidebar */}
        <aside className="hidden lg:block w-64 shrink-0">
          <nav
            aria-label="Primary"
            className="sticky top-20 bg-canvas rounded-3xl p-3 border border-[#d7dcd4]"
          >
            <ul className="space-y-1">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      end={item.end}
                      className={({ isActive }) =>
                        `flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-sm font-semibold transition-colors ${
                          isActive
                            ? 'bg-brand-primary text-ink'
                            : 'text-ink-body hover:bg-canvas-soft hover:text-ink'
                        }`
                      }
                    >
                      <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                      <span>{item.label}</span>
                    </NavLink>
                  </li>
                );
              })}
            </ul>

            <div className="mt-4 pt-4 border-t border-canvas-soft px-2">
              <div className="rounded-2xl bg-ink text-white p-3.5">
                <div className="text-[11px] font-bold uppercase tracking-wider text-brand-primary">
                  Decision Support
                </div>
                <p className="text-xs text-canvas-soft/90 mt-1 leading-relaxed">
                  All forecasts & OR-Tools allocations require authorized human approval.
                </p>
              </div>
            </div>
          </nav>
        </aside>

        {/* Mobile Navigation Drawer */}
        {mobileMenuOpen && (
          <div className="fixed inset-0 z-40 lg:hidden flex">
            <div
              className="fixed inset-0 bg-ink/40"
              onClick={() => setMobileMenuOpen(false)}
              aria-hidden="true"
            />
            <nav
              aria-label="Mobile Primary"
              className="relative z-50 w-72 max-w-[82vw] bg-canvas h-full p-4 overflow-y-auto shadow-2xl"
            >
              <div className="flex items-center justify-between mb-4 pb-3 border-b border-canvas-soft">
                <span className="font-black text-base text-ink">BloomHealth Navigation</span>
                <button
                  type="button"
                  onClick={() => setMobileMenuOpen(false)}
                  aria-label="Close navigation menu"
                  className="p-2 rounded-full bg-canvas-soft text-ink"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
              <ul className="space-y-1">
                {NAV_ITEMS.map((item) => {
                  const Icon = item.icon;
                  return (
                    <li key={item.to}>
                      <NavLink
                        to={item.to}
                        end={item.end}
                        className={({ isActive }) =>
                          `flex items-center gap-3 px-3.5 py-3 rounded-2xl text-sm font-semibold ${
                            isActive ? 'bg-brand-primary text-ink' : 'text-ink-body hover:bg-canvas-soft'
                          }`
                        }
                      >
                        <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                        <span>{item.label}</span>
                      </NavLink>
                    </li>
                  );
                })}
              </ul>
              <div className="mt-4 pt-4 border-t border-canvas-soft">
                <div className="rounded-2xl bg-ink text-white p-3.5">
                  <div className="text-[11px] font-bold uppercase tracking-wider text-brand-primary">
                    Decision Support
                  </div>
                  <p className="text-xs text-canvas-soft/90 mt-1 leading-relaxed">
                    All forecasts & OR-Tools allocations require authorized human approval.
                  </p>
                </div>
              </div>
            </nav>
          </div>
        )}

        {/* Page Content */}
        <main id="main-content" className="flex-1 min-w-0 space-y-5">
          <SyntheticBanner />
          <Outlet />
        </main>
      </div>

      {/* Footer */}
      <footer className="bg-ink text-canvas-soft mt-10 py-6 px-4 lg:px-6">
        <div className="max-w-[1600px] mx-auto flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2 text-xs">
          <div>
            <span className="font-bold text-brand-primary">BloomHealth</span> — Predict problems. Optimize resources. Improve hospital operations.
          </div>
          <div className="text-ink-mute">
            Synthetic Hackathon Prototype · Non-clinical operational decision-support only.
          </div>
        </div>
      </footer>

      {/* Demo Admin Sign-in Modal */}
      <dialog
        ref={loginDialogRef}
        aria-labelledby="demo-login-title"
        onClose={() => setLoginOpen(false)}
        className="rounded-3xl p-0 max-w-md w-[calc(100%-2rem)] bg-canvas text-ink border border-[#d5dad2] shadow-xl"
      >
        <form onSubmit={handleDemoLogin} className="p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h1 id="demo-login-title" className="text-lg font-bold text-ink">
              Demo Administrator Sign In
            </h1>
            <button
              type="button"
              onClick={() => setLoginOpen(false)}
              aria-label="Close sign in dialog"
              className="p-1.5 rounded-full bg-canvas-soft text-ink"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
          <p className="text-xs text-ink-body">
            Use the pre-filled synthetic demonstration administrator credentials to authenticate API actions with JWT.
          </p>
          <div>
            <label htmlFor="demo-email" className="block text-xs font-semibold text-ink mb-1">
              Email
            </label>
            <input
              id="demo-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-ink bg-canvas text-sm"
            />
          </div>
          <div>
            <label htmlFor="demo-password" className="block text-xs font-semibold text-ink mb-1">
              Password
            </label>
            <input
              id="demo-password"
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-ink bg-canvas text-sm"
            />
          </div>
          {authError && <p className="text-xs font-semibold text-semantic-negative">{authError}</p>}
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setLoginOpen(false)}
              className="px-4 py-2 rounded-3xl bg-canvas-soft text-ink text-sm font-semibold"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-5 py-2 rounded-3xl bg-brand-primary text-ink text-sm font-semibold hover:bg-brand-active"
            >
              Sign In
            </button>
          </div>
        </form>
      </dialog>
    </div>
  );
}
