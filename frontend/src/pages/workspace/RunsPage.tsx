import { useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowRight, FlaskConical, History, MessagesSquare, Search } from 'lucide-react';
import { Badge, Button, EmptyState, ErrorState, Panel, Skeleton, Stat, StatusPill } from '../../components/ui';
import { useAsync } from '../../hooks/useAsync';
import { api } from '../../lib/api';
import { cx, dateTime, score } from '../../lib/format';

export function RunsPage() {
  const [params, setParams] = useSearchParams();
  const selected = params.get('run') ?? '';
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const runs = useAsync(() => api.runs(), []);
  const detail = useAsync(() => (selected ? api.run(selected) : Promise.resolve(null)), [selected]);

  const statuses = useMemo(
    () => [...new Set((runs.data ?? []).map((item) => item.status).filter(Boolean))].sort(),
    [runs.data],
  );
  const visible = (runs.data ?? []).filter((item) => {
    const queryOk = !query || `${item.run_id} ${item.model ?? ''} ${item.run_dir}`.toLowerCase().includes(query.toLowerCase());
    const statusOk = status === 'all' || item.status === status;
    return queryOk && statusOk;
  });

  const select = (runId: string) => {
    const next = new URLSearchParams(params);
    if (runId) next.set('run', runId);
    else next.delete('run');
    setParams(next, { replace: true });
  };

  return (
    <div className="space-y-6">
      <div>
        <p className="mono-label">Run history</p>
        <h2 className="mt-1 text-2xl font-semibold tracking-tight text-white">Every persisted factory run</h2>
        <p className="mt-1 text-sm text-muted">Run directories are discovered from the engine. Selecting a run loads its actual manifest and scorecards.</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Discovered runs" value={runs.loading ? '—' : (runs.data ?? []).length} hint="From manifests" />
        <Stat label="Completed" value={runs.loading ? '—' : (runs.data ?? []).filter((item) => item.status === 'COMPLETED').length} tone="success" />
        <Stat label="Selected" value={selected ? '1' : '0'} hint={selected || 'Choose a run below'} tone="accent" />
      </div>

      <div className="grid gap-5 xl:grid-cols-[1.05fr_0.95fr]">
        <Panel className="p-0">
          <div className="flex flex-wrap gap-3 border-b border-white/[0.07] p-5">
            <label className="relative min-w-[220px] flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
              <input
                className="control pl-9"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search run id, model or path"
                aria-label="Search runs"
              />
            </label>
            <select className="control w-auto" value={status} onChange={(event) => setStatus(event.target.value)} aria-label="Filter by status">
              <option value="all">All statuses</option>
              {statuses.map((value) => <option key={value} value={value}>{value}</option>)}
            </select>
          </div>
          {runs.loading ? (
            <div className="space-y-2 p-5"><Skeleton className="h-14" /><Skeleton className="h-14" /><Skeleton className="h-14" /></div>
          ) : runs.error ? (
            <div className="p-5"><ErrorState message={runs.error} onRetry={runs.reload} /></div>
          ) : !visible.length ? (
            <div className="p-5"><EmptyState icon={<History className="h-5 w-5" />} title="No matching runs" description="Try a different search or status filter." /></div>
          ) : (
            <div className="max-h-[760px] divide-y divide-white/[0.06] overflow-y-auto">
              {visible.map((run) => (
                <button
                  key={run.run_id}
                  type="button"
                  onClick={() => select(run.run_id)}
                  className={cx(
                    'flex w-full flex-wrap items-center gap-3 px-5 py-4 text-left transition-colors hover:bg-white/[0.03]',
                    selected === run.run_id && 'bg-forge-blue/[0.09]',
                  )}
                >
                  <span className="min-w-[190px] font-mono text-xs text-slate-200">{run.run_id}</span>
                  <StatusPill status={run.status ?? 'UNKNOWN'} />
                  <span className="text-xs text-muted">{run.model ?? 'unknown model'}</span>
                  <span className="ml-auto font-mono text-sm text-white">{score(run.score)}</span>
                  <ArrowRight className="h-3.5 w-3.5 text-muted" />
                </button>
              ))}
            </div>
          )}
        </Panel>

        <Panel className="p-0">
          <div className="border-b border-white/[0.07] px-6 py-5">
            <p className="mono-label">Run detail</p>
            <h3 className="mt-1 text-base font-semibold text-white">{selected || 'No run selected'}</h3>
          </div>
          {!selected ? (
            <div className="p-6"><EmptyState title="Select a run" description="Run details, scores and links are loaded from persisted artifacts." /></div>
          ) : detail.loading ? (
            <div className="space-y-3 p-6"><Skeleton className="h-20" /><Skeleton className="h-40" /></div>
          ) : detail.error ? (
            <div className="p-6"><ErrorState message={detail.error} onRetry={detail.reload} /></div>
          ) : !detail.data ? (
            <div className="p-6"><EmptyState title="Artifacts unavailable" description="This run could not be read." /></div>
          ) : (
            <div className="max-h-[760px] overflow-y-auto p-6">
              <div className="flex flex-wrap items-center gap-2">
                <StatusPill status={detail.data.status} />
                <Badge tone="neutral">{detail.data.agent?.agent_name ?? 'Agent'}</Badge>
                {detail.data.status === 'FAILED' && detail.data.error ? <Badge tone="danger">Run error recorded</Badge> : null}
              </div>
              <dl className="mt-5 space-y-2 text-xs">
                <div className="flex justify-between gap-4"><dt className="text-muted">Created</dt><dd className="text-slate-200">{dateTime(detail.data.created_at)}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Model</dt><dd className="font-mono text-slate-200">{detail.data.model || '—'}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Initial score</dt><dd className="font-mono text-slate-200">{score(detail.data.initial?.overall_score)}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Final score</dt><dd className="font-mono text-white">{score(detail.data.final?.overall_score)}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Cases</dt><dd className="text-slate-200">{detail.data.final?.passed_cases ?? 0}/{detail.data.final?.total_cases ?? 0}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Documents</dt><dd className="text-slate-200">{detail.data.documents?.length ?? 0}</dd></div>
              </dl>
              {detail.data.notes?.length ? (
                <div className="mt-4 rounded-lg border border-white/[0.07] bg-white/[0.02] p-3">
                  <p className="mono-label">Manifest notes</p>
                  <ul className="mt-2 space-y-1 text-xs leading-5 text-slate-300">{detail.data.notes.map((note) => <li key={note}>• {note}</li>)}</ul>
                </div>
              ) : null}
              {detail.data.error ? <p className="mt-3 rounded-lg border border-forge-danger/20 bg-forge-danger/[0.05] p-3 text-xs text-red-200">{detail.data.error}</p> : null}
              <details className="mt-4 rounded-lg border border-white/[0.07] bg-white/[0.02] p-4">
                <summary className="cursor-pointer text-sm font-semibold text-white">Brief</summary>
                <p className="mt-2 whitespace-pre-wrap text-xs leading-6 text-muted">{detail.data.brief || 'No brief recorded.'}</p>
              </details>
              <p className="mt-4 truncate font-mono text-[10px] text-muted">{detail.data.run_dir}</p>
              <div className="mt-5 grid gap-2 sm:grid-cols-3">
                <Link to={`/app/evaluation?run=${encodeURIComponent(selected)}`} className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-white/12 bg-white/[0.04] px-3 py-2 text-xs font-semibold text-slate-100 hover:bg-white/[0.08]"><FlaskConical className="h-3.5 w-3.5" /> Evaluation</Link>
                <Link to={`/app/playground?run=${encodeURIComponent(selected)}`} className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-white/12 bg-white/[0.04] px-3 py-2 text-xs font-semibold text-slate-100 hover:bg-white/[0.08]"><MessagesSquare className="h-3.5 w-3.5" /> Playground</Link>
                <Link to={`/app/artifacts?run=${encodeURIComponent(selected)}`} className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-white/12 bg-white/[0.04] px-3 py-2 text-xs font-semibold text-slate-100 hover:bg-white/[0.08]">Artifacts</Link>
              </div>
              <div className="mt-4 flex justify-end"><Button variant="ghost" size="sm" onClick={() => select('')}>Clear selection</Button></div>
            </div>
          )}
        </Panel>
      </div>
    </div>
  );
}
