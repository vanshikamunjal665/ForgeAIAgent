import { Link } from 'react-router-dom';
import { ArrowRight, Boxes, FlaskConical, Play, Plus, Sparkles } from 'lucide-react';
import { Badge, Button, EmptyState, ErrorState, Skeleton, Stat, StatusPill, panelClasses } from '../../components/ui';
import { useAsync } from '../../hooks/useAsync';
import { api } from '../../lib/api';
import { dateTime, score } from '../../lib/format';

export function OverviewPage() {
  const runs = useAsync(() => api.runs(), []);
  const health = useAsync(() => api.health(), []);
  const items = runs.data ?? [];
  const completed = items.filter((item) => item.status === 'COMPLETED');
  const scored = items.filter((item) => typeof item.score === 'number');
  const mean = scored.length ? scored.reduce((sum, item) => sum + (item.score ?? 0), 0) / scored.length : null;

  return (
    <div className="space-y-7">
      <section className={`${panelClasses} relative overflow-hidden p-6 sm:p-8`}>
        <div className="pointer-events-none absolute -right-20 -top-24 h-64 w-64 rounded-full bg-forge-blue/[0.1] blur-3xl" aria-hidden />
        <div className="relative flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-2xl">
            <p className="mono-label">Factory overview</p>
            <h2 className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-3xl">Build with evidence, not intuition.</h2>
            <p className="mt-3 text-sm leading-7 text-muted">
              Start a new run from a brief and documents, or inspect the two committed demo agents.
              Every number below is read from persisted runs — no sample metrics.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link to="/app/factory" className="inline-flex items-center gap-2 rounded-lg bg-gradient-to-r from-forge-blue to-forge-cyan px-4 py-2.5 text-sm font-semibold text-[#04111f] hover:brightness-110">
                <Plus className="h-4 w-4" /> New agent run
              </Link>
              <Link to="/app/playground" className="inline-flex items-center gap-2 rounded-lg border border-white/12 bg-white/[0.045] px-4 py-2.5 text-sm font-semibold text-slate-100 hover:bg-white/[0.08]">
                <Play className="h-4 w-4" /> Open playground
              </Link>
            </div>
          </div>
          <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-white/[0.025] px-4 py-3">
            <span className={`h-2 w-2 rounded-full ${health.data?.available ? 'bg-forge-success' : 'bg-forge-danger'}`} aria-hidden />
            <div>
              <p className="text-xs font-semibold text-white">{health.data?.available ? 'Engine online' : 'Engine offline'}</p>
              <p className="font-mono text-[10px] text-muted">{health.data?.model ?? 'no model detected'}</p>
            </div>
          </div>
        </div>
      </section>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Persisted runs" value={runs.loading ? '—' : items.length} hint="From manifests" />
        <Stat label="Completed" value={runs.loading ? '—' : completed.length} hint="Status = COMPLETED" tone="success" />
        <Stat label="Mean final score" value={runs.loading ? '—' : score(mean)} hint="Scored runs only" tone="accent" />
        <Stat label="Backend" value={health.loading ? '—' : 'Ollama'} hint={health.data?.model ?? 'Local model'} />
      </div>

      <section className={panelClasses}>
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.07] px-6 py-5">
          <div>
            <p className="mono-label">Recent activity</p>
            <h3 className="mt-1 text-base font-semibold text-white">Factory runs</h3>
          </div>
          <Link to="/app/runs" className="inline-flex items-center gap-1.5 text-xs font-semibold text-forge-cyan hover:text-white">
            All runs <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        {runs.loading ? (
          <div className="space-y-3 p-6"><Skeleton className="h-12" /><Skeleton className="h-12" /><Skeleton className="h-12" /></div>
        ) : runs.error ? (
          <div className="p-6"><ErrorState message={runs.error} onRetry={runs.reload} /></div>
        ) : !items.length ? (
          <div className="p-6"><EmptyState icon={<Boxes className="h-5 w-5" />} title="No runs yet" description="Create your first agent run from the factory workspace." action={<Link to="/app/factory" className="text-sm font-semibold text-forge-cyan">Open factory →</Link>} /></div>
        ) : (
          <div className="divide-y divide-white/[0.06]">
            {items.slice(0, 6).map((run) => (
              <Link key={run.run_id} to={`/app/runs?run=${encodeURIComponent(run.run_id)}`} className="flex flex-wrap items-center gap-4 px-6 py-4 transition-colors hover:bg-white/[0.025]">
                <span className="min-w-[190px] font-mono text-xs text-slate-200">{run.run_id}</span>
                <StatusPill status={run.status ?? 'UNKNOWN'} />
                <span className="text-xs text-muted">{run.model ?? 'unknown model'}</span>
                <span className="ml-auto text-sm font-semibold text-white">{score(run.score)}</span>
                <ArrowRight className="h-3.5 w-3.5 text-muted" />
              </Link>
            ))}
          </div>
        )}
      </section>

      <div className="grid gap-4 md:grid-cols-3">
        {[
          { to: '/app/factory', icon: Sparkles, title: 'Agent Factory', text: 'Guided eight-step workflow backed by the real pipeline.' },
          { to: '/app/evaluation', icon: FlaskConical, title: 'Evaluation', text: 'Case-level scores, failures and patch history.' },
          { to: '/app/demos', icon: Boxes, title: 'Guided demo', text: 'Walk a real HR or ship-spares run end to end.' },
        ].map((card) => {
          const Icon = card.icon;
          return (
            <Link key={card.to} to={card.to} className={`${panelClasses} group p-5 transition-colors hover:border-forge-blue/35`}>
              <Icon className="h-5 w-5 text-forge-cyan" aria-hidden />
              <div className="mt-4 flex items-center gap-2">
                <h4 className="text-sm font-semibold text-white">{card.title}</h4>
                <Badge tone="neutral">Open</Badge>
              </div>
              <p className="mt-2 text-xs leading-6 text-muted">{card.text}</p>
            </Link>
          );
        })}
      </div>

      <p className="text-right text-xs text-muted">{dateTime(new Date().toISOString())} · All figures loaded from the API</p>
    </div>
  );
}
