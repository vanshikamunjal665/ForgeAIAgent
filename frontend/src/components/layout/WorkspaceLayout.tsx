import { useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import {
  Activity,
  Boxes,
  ChevronLeft,
  ChevronRight,
  FileCode2,
  FlaskConical,
  History,
  LayoutDashboard,
  Layers3,
  Menu,
  MessagesSquare,
  Settings2,
  Sparkles,
  X,
} from 'lucide-react';
import { Logo } from '../brand/Logo';
import { Badge, StaticNotice } from '../ui';
import { useAsync } from '../../hooks/useAsync';
import { STATIC_MODE, api } from '../../lib/api';
import { cx } from '../../lib/format';

const groups = [
  {
    label: 'Workspace',
    items: [
      { to: '/app', label: 'Overview', icon: LayoutDashboard, end: true },
      { to: '/app/factory', label: 'Agent Factory', icon: Sparkles },
      { to: '/app/playground', label: 'Playground', icon: MessagesSquare },
      { to: '/app/evaluation', label: 'Evaluation', icon: FlaskConical },
    ],
  },
  {
    label: 'Engineering',
    items: [
      { to: '/app/runs', label: 'Run history', icon: History },
      { to: '/app/artifacts', label: 'Artifact explorer', icon: FileCode2 },
      { to: '/app/demos', label: 'Demo mode', icon: Layers3 },
      { to: '/app/config', label: 'Configuration', icon: Settings2 },
    ],
  },
];

function SidebarNav({ onNavigate, collapsed }: { onNavigate?: () => void; collapsed: boolean }) {
  return (
    <nav className="flex-1 space-y-7 overflow-y-auto px-3 py-5" aria-label="Workspace">
      {groups.map((group) => (
        <div key={group.label}>
          {!collapsed ? <p className="mono-label mb-2 px-3">{group.label}</p> : <div className="mx-3 mb-3 h-px bg-white/10" />}
          <ul className="space-y-1">
            {group.items.map((item) => {
              const Icon = item.icon;
              return (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    end={'end' in item ? Boolean(item.end) : false}
                    onClick={onNavigate}
                    title={collapsed ? item.label : undefined}
                    className={({ isActive }) =>
                      cx(
                        'group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                        collapsed && 'justify-center px-2',
                        isActive
                          ? 'bg-forge-blue/[0.14] text-white shadow-[inset_2px_0_0_0_#4cc9f0]'
                          : 'text-slate-400 hover:bg-white/[0.05] hover:text-slate-100',
                      )
                    }
                  >
                    <Icon className="h-[18px] w-[18px] shrink-0" aria-hidden />
                    {!collapsed ? <span>{item.label}</span> : null}
                  </NavLink>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}

export function WorkspaceLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const health = useAsync(() => api.health(), []);

  const current = [...groups.flatMap((group) => group.items)].find(
    (item) => item.to === location.pathname,
  );

  return (
    <div className="min-h-screen bg-ink-950">
      <aside
        className={cx(
          'fixed inset-y-0 left-0 z-40 hidden flex-col border-r border-white/[0.07] bg-ink-900/95 backdrop-blur-xl transition-[width] duration-300 lg:flex',
          collapsed ? 'w-[76px]' : 'w-[248px]',
        )}
      >
        <div className={cx('flex h-16 items-center border-b border-white/[0.07] px-5', collapsed && 'justify-center px-0')}>
          <Link to="/" aria-label="ForgeAI home">
            <Logo compact={collapsed} />
          </Link>
        </div>
        <SidebarNav collapsed={collapsed} />
        <div className="border-t border-white/[0.07] p-3">
          <button
            type="button"
            onClick={() => setCollapsed((value) => !value)}
            className="flex w-full items-center justify-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-muted hover:bg-white/[0.05] hover:text-white"
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <><ChevronLeft className="h-4 w-4" /> Collapse</>}
          </button>
        </div>
      </aside>

      <div className={cx('transition-[padding] duration-300', collapsed ? 'lg:pl-[76px]' : 'lg:pl-[248px]')}>
        <header className="sticky top-0 z-30 border-b border-white/[0.07] bg-ink-950/85 backdrop-blur-xl">
          <div className="flex h-16 items-center gap-4 px-5 sm:px-7">
            <button
              type="button"
              className="rounded-lg p-2 text-slate-300 hover:bg-white/[0.06] lg:hidden"
              aria-label="Open workspace navigation"
              onClick={() => setMobileOpen(true)}
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <p className="mono-label">Workspace</p>
              <h1 className="truncate text-sm font-semibold text-white">{current?.label ?? 'ForgeAI'}</h1>
            </div>
            <div className="ml-auto flex items-center gap-3">
              {STATIC_MODE ? (
                <Badge tone="warning"><Activity className="h-3 w-3" /> Static demo</Badge>
              ) : health.data?.available ? (
                <Badge tone="success"><Activity className="h-3 w-3" /> {health.data.model}</Badge>
              ) : (
                <Badge tone="danger"><Activity className="h-3 w-3" /> API offline</Badge>
              )}
              <Link to="/" className="hidden text-xs font-medium text-muted hover:text-white sm:block">Site</Link>
            </div>
          </div>
        </header>
        <main className="mx-auto max-w-[1500px] space-y-5 px-5 py-7 sm:px-7 lg:px-9">
          {STATIC_MODE ? <StaticNotice /> : null}
          <Outlet />
        </main>
      </div>

      {mobileOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            type="button"
            className="absolute inset-0 bg-black/70 backdrop-blur-sm"
            aria-label="Close workspace navigation"
            onClick={() => setMobileOpen(false)}
          />
          <div className="relative flex h-full w-[280px] flex-col border-r border-white/10 bg-ink-900">
            <div className="flex h-16 items-center justify-between border-b border-white/[0.07] px-5">
              <Logo />
              <button type="button" className="rounded-lg p-2 text-muted hover:bg-white/[0.06]" onClick={() => setMobileOpen(false)} aria-label="Close navigation">
                <X className="h-5 w-5" />
              </button>
            </div>
            <SidebarNav onNavigate={() => setMobileOpen(false)} collapsed={false} />
          </div>
        </div>
      ) : null}

      <div className="pointer-events-none fixed bottom-5 right-5 hidden items-center gap-2 rounded-full border border-white/10 bg-ink-900/85 px-3 py-2 text-[11px] text-muted backdrop-blur lg:flex">
        <Boxes className="h-3.5 w-3.5 text-forge-cyan" /> Engine {health.data?.model ?? 'unavailable'}
      </div>
    </div>
  );
}
