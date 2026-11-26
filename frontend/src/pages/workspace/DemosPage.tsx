import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  ArrowLeft,
  ArrowRight,
  Bot,
  FileText,
  FlaskConical,
  Layers3,
  ScanSearch,
  Sparkles,
  TableProperties,
  Workflow,
} from 'lucide-react';
import { Badge, Button, EmptyState, ErrorState, Meter, Panel, Skeleton, Stat, StatusPill } from '../../components/ui';
import { useDemoRuns } from '../../hooks/useDemoRuns';
import { cx, dateTime, percent, score } from '../../lib/format';
import type { RunDetail } from '../../types';

const demos = [
  {
    key: 'hr_policy',
    name: 'HR Policy Assistant',
    description: 'Shore-staff policy questions answered from a handbook, leave policy and code of conduct.',
    icon: FileText,
  },
  {
    key: 'ship_spares',
    name: 'Ship Spares Assistant',
    description: 'Procurement and catalogue questions answered from policy documents, supplier terms and a CSV snapshot.',
    icon: TableProperties,
  },
] as const;

const steps = [
  { label: 'Brief', icon: Sparkles },
  { label: 'Evidence', icon: ScanSearch },
  { label: 'Agent', icon: Workflow },
  { label: 'Evaluation', icon: FlaskConical },
  { label: 'Optimization', icon: Layers3 },
  { label: 'Playground', icon: Bot },
] as const;

function demoKey(detail: RunDetail): string {
  const path = detail.run_dir.replace(/\\/g, '/');
  return demos.find((demo) => path.includes(`/demos/${demo.key}/`))?.key ?? '';
}

export function DemosPage() {
  const { runs, details } = useDemoRuns();
  const [params, setParams] = useSearchParams();
  const [step, setStep] = useState(0);
  const all = Object.values(details);
  const requestedDemo = params.get('demo') ?? '';
  const requestedRun = params.get('run') ?? '';
  const selected = all.find((item) => item.run_id === requestedRun)
    ?? all.find((item) => demoKey(item) === requestedDemo)
    ?? all[0];
  const selectedKey = selected ? demoKey(selected) : '';

  const selectDemo = (runId: string) => {
    setStep(0);
    const next = new URLSearchParams();
    next.set('run', runId);
    setParams(next, { replace: true });
  };

  const content = () => {
    if (!selected) return null;
    switch (step) {
      case 0:
        return (
          <div className="space-y-4">
            <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-5">
              <p className="mono-label">Original brief</p>
              <p className="mt-3 whitespace-pre-wrap text-sm leading-7 text-slate-200">{selected.brief || 'No brief recorded in the manifest.'}</p>
            </div>
            <div>
              <p className="mono-label">Requirements derived by intake</p>
              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
                  <p className="mono-label">Audience</p><p className="mt-1.5 text-sm text-slate-200">{selected.requirements?.audience || '—'}</p>
                </div>
                <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
                  <p className="mono-label">Tone</p><p className="mt-1.5 text-sm text-slate-200">{selected.requirements?.tone || '—'}</p>
                </div>
              </div>
              <p className="mt-3 rounded-xl border border-white/[0.08] bg-white/[0.02] p-4 text-sm leading-6 text-slate-200">{selected.requirements?.scope || 'No scope recorded.'}</p>
            </div>
            <div className="grid gap-3 md:grid-cols-2">
              <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
                <p className="mono-label">Must answer</p>
                <ul className="mt-2 space-y-1.5 text-xs leading-5 text-slate-300">
                  {(selected.requirements?.must_answer ?? []).map((item) => <li key={item.topic}>• {item.topic}</li>)}
                </ul>
              </div>
              <div className="rounded-xl border border-forge-danger/20 bg-forge-danger/[0.04] p-4">
                <p className="mono-label text-forge-danger">Must refuse</p>
                <ul className="mt-2 space-y-1.5 text-xs leading-5 text-red-100/80">
                  {(selected.requirements?.must_refuse ?? []).map((item) => <li key={item}>• {item}</li>)}
                </ul>
              </div>
            </div>
          </div>
        );

      case 1:
        return (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-3">
              <StatusPill status={selected.groundability?.status ?? 'UNKNOWN'} />
              <span className="text-sm text-muted">{selected.groundability?.evidence_matrix?.length ?? 0} topic(s) assessed</span>
            </div>
            <div className="space-y-2">
              {(selected.groundability?.evidence_matrix ?? []).map((item) => (
                <div key={item.topic} className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-medium text-slate-200">{item.topic}</span>
                    <Badge tone={item.supported ? 'success' : 'danger'}>{item.supported ? 'Supported' : 'Unsupported'}</Badge>
                  </div>
                  <div className="mt-2"><Meter value={item.score} /></div>
                  <p className="mt-2 font-mono text-[10px] text-muted">{item.best_doc_id || 'no document'} · {item.best_chunk_id || 'no chunk'}</p>
                  {item.excerpt ? <p className="mt-2 line-clamp-3 text-xs leading-5 text-muted">{item.excerpt}</p> : null}
                </div>
              ))}
            </div>
            {selected.groundability?.notes?.length ? (
              <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4 text-xs leading-6 text-muted">
                {selected.groundability.notes.join(' · ')}
              </div>
            ) : null}
          </div>
        );

      case 2:
        return (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="mono-label">Generated definition</p>
                <h3 className="mt-1 text-lg font-semibold text-white">{selected.agent?.agent_name ?? 'Agent'}</h3>
              </div>
              <Badge tone="neutral">{selected.model}</Badge>
            </div>
            <details className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
              <summary className="cursor-pointer text-sm font-semibold text-white">System prompt</summary>
              <pre className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap font-mono text-[11px] leading-6 text-slate-300">{selected.agent?.system_prompt || 'No prompt recorded.'}</pre>
            </details>
            <div className="grid gap-3 md:grid-cols-2">
              <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
                <p className="mono-label">Retrieval</p>
                <dl className="mt-3 space-y-2 text-xs">
                  <div className="flex justify-between"><dt className="text-muted">Top-K</dt><dd className="font-mono text-slate-200">{selected.agent?.retrieval_config?.top_k ?? '—'}</dd></div>
                  <div className="flex justify-between"><dt className="text-muted">Threshold</dt><dd className="font-mono text-slate-200">{selected.agent?.retrieval_config?.threshold ?? '—'}</dd></div>
                  <div className="flex justify-between"><dt className="text-muted">Chunk size</dt><dd className="font-mono text-slate-200">{selected.agent?.retrieval_config?.chunk_chars ?? '—'}</dd></div>
                  <div className="flex justify-between"><dt className="text-muted">Strategy</dt><dd className="text-slate-200">{selected.agent?.retrieval_config?.strategy ?? '—'}</dd></div>
                </dl>
              </div>
              <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
                <p className="mono-label">Selected tools</p>
                {Object.keys(selected.tools?.selected ?? {}).length ? (
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {Object.entries(selected.tools.selected).map(([name, reason]) => (
                      <div key={name} className="rounded-lg border border-forge-violet/20 bg-forge-violet/[0.06] px-2.5 py-2">
                        <p className="font-mono text-[11px] text-forge-violet">{name}</p>
                        <p className="mt-1 text-[10px] leading-4 text-muted">{String(reason)}</p>
                      </div>
                    ))}
                  </div>
                ) : <p className="mt-3 text-xs text-muted">No tools attached for this brief.</p>}
              </div>
            </div>
            <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
              <p className="mono-label">Documents used</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {(selected.documents ?? []).map((doc) => (
                  <span key={doc.doc_id} className="rounded-md border border-white/[0.08] px-2 py-1 font-mono text-[10px] text-slate-300">{doc.filename}</span>
                ))}
              </div>
            </div>
          </div>
        );

      case 3:
        return (
          <div className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-3">
              <Stat label="Initial" value={score(selected.initial?.overall_score)} />
              <Stat label="Final" value={score(selected.final?.overall_score)} tone="accent" />
              <Stat label="Passed" value={`${selected.final?.passed_cases ?? 0}/${selected.final?.total_cases ?? 0}`} tone="success" />
            </div>
            <div className="space-y-2">
              {(selected.final?.cases ?? []).slice(0, 8).map((item) => (
                <div key={item.case_id} className="flex flex-wrap items-center gap-3 rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
                  <span className="font-mono text-xs text-forge-cyan">{item.case_id}</span>
                  <span className={cx('h-2 w-2 rounded-full', item.passed ? 'bg-forge-success' : 'bg-forge-danger')} aria-hidden />
                  <span className="min-w-[220px] flex-1 text-xs text-slate-300">{item.question}</span>
                  <Badge tone="neutral">{item.category}</Badge>
                  <span className="font-mono text-xs text-white">{score(item.final_score)}</span>
                </div>
              ))}
            </div>
            {selected.final?.validation_note ? <p className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-3 text-xs leading-5 text-muted">{selected.final.validation_note}</p> : null}
            <Link to={`/app/evaluation?run=${encodeURIComponent(selected.run_id)}`} className="inline-flex items-center gap-1.5 text-sm font-semibold text-forge-cyan hover:text-white">Open full evaluation <ArrowRight className="h-4 w-4" /></Link>
          </div>
        );

      case 4:
        return (
          <div className="space-y-3">
            {selected.iterations.length ? selected.iterations.map((iteration) => (
              <div key={iteration.iteration} className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <Badge tone={iteration.score_after > iteration.score_before ? 'success' : 'warning'}>Iteration {iteration.iteration}</Badge>
                  <span className="font-mono text-xs text-muted">{score(iteration.score_before)} → {score(iteration.score_after)}</span>
                </div>
                <p className="mt-3 text-sm text-slate-200">{iteration.stop_reason || 'No stop reason recorded'}</p>
                <div className="mt-3 space-y-2">
                  {iteration.changes.map((change, index) => (
                    <p key={`${change.target}-${index}`} className="text-xs leading-5 text-muted">
                      <span className="font-mono text-forge-cyan">{change.kind}</span> · {change.target} · {change.addressed_case_ids.length} case(s)
                    </p>
                  ))}
                </div>
                <p className="mt-2 text-[11px] text-muted">{dateTime(iteration.timestamp)}</p>
              </div>
            )) : <p className="text-sm text-muted">No optimization iterations were recorded for this run.</p>}
            <p className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-3 text-xs leading-5 text-muted">
              Patches are kept only when a re-evaluation improves the score. Reverted patches remain in the log.
            </p>
          </div>
        );

      case 5:
        return (
          <div className="space-y-4">
            <p className="text-sm leading-7 text-muted">
              Ask the generated agent directly. Questions below come from this run's persisted evaluation cases; answers come from the live runner.
            </p>
            <div className="space-y-2">
              {(selected.evals?.cases ?? []).slice(0, 4).map((item) => (
                <Link
                  key={item.case_id}
                  to={`/app/playground?run=${encodeURIComponent(selected.run_id)}`}
                  className="block rounded-xl border border-white/[0.08] bg-white/[0.02] p-4 text-sm leading-6 text-slate-300 transition-colors hover:border-forge-blue/30 hover:text-white"
                >
                  <span className="font-mono text-[10px] text-forge-cyan">{item.case_id}</span>
                  <span className="ml-3">{item.question}</span>
                  <ArrowRight className="ml-2 inline h-3.5 w-3.5" />
                </Link>
              ))}
            </div>
            <Link to={`/app/playground?run=${encodeURIComponent(selected.run_id)}`} className="inline-flex items-center gap-2 rounded-lg bg-gradient-to-r from-forge-blue to-forge-cyan px-4 py-2.5 text-sm font-semibold text-[#04111f] hover:brightness-110">
              <Bot className="h-4 w-4" /> Open playground for this agent
            </Link>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <p className="mono-label">Demo mode</p>
        <h2 className="mt-1 text-2xl font-semibold tracking-tight text-white">Guided walkthroughs from real runs</h2>
        <p className="mt-1 text-sm text-muted">Each step reads a persisted artifact from the demo directories. No scores or answers are fabricated.</p>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        {demos.map((demo) => {
          const Icon = demo.icon;
          const match = all.find((item) => demoKey(item) === demo.key);
          const active = selectedKey === demo.key;
          return (
            <button
              key={demo.key}
              type="button"
              onClick={() => match ? selectDemo(match.run_id) : setParams({ demo: demo.key })}
              className={cx(
                'rounded-xl border p-5 text-left transition-colors',
                active ? 'border-forge-cyan/45 bg-forge-blue/[0.1]' : 'border-white/[0.08] bg-white/[0.02] hover:border-white/20',
              )}
            >
              <div className="flex items-start justify-between gap-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-lg border border-forge-blue/25 bg-forge-blue/[0.08] text-forge-cyan"><Icon className="h-4 w-4" /></span>
                {match ? <StatusPill status={match.status} /> : <Badge tone="warning">Unavailable</Badge>}
              </div>
              <h3 className="mt-4 text-base font-semibold text-white">{demo.name}</h3>
              <p className="mt-2 text-xs leading-6 text-muted">{demo.description}</p>
              <p className="mt-4 truncate font-mono text-[10px] text-muted">{match?.run_id ?? 'Run artifacts not loaded'}</p>
            </button>
          );
        })}
      </div>

      {runs.loading ? (
        <Panel><Skeleton className="h-80 w-full" /></Panel>
      ) : runs.error ? (
        <ErrorState message={runs.error} onRetry={runs.reload} />
      ) : !selected ? (
        <EmptyState icon={<Layers3 className="h-5 w-5" />} title="Demo artifacts unavailable" description="Start the API from the repository root, then reload this page. The demo directories are preserved." />
      ) : (
        <Panel className="p-0">
          <div className="border-b border-white/[0.07] p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="mono-label">{selectedKey || 'Persisted run'}</p>
                <h3 className="mt-1 text-lg font-semibold text-white">{selected.agent?.agent_name ?? selected.run_id}</h3>
              </div>
              <Badge tone="neutral">{selected.final?.total_cases ?? 0} eval cases</Badge>
            </div>
            <nav className="mt-5 grid grid-cols-3 gap-2 sm:grid-cols-6" aria-label="Demo steps">
              {steps.map((item, index) => {
                const Icon = item.icon;
                return (
                  <button
                    key={item.label}
                    type="button"
                    onClick={() => setStep(index)}
                    className={cx(
                      'rounded-lg border px-2 py-3 text-center transition-colors',
                      step === index ? 'border-forge-cyan/40 bg-forge-blue/[0.1] text-white' : 'border-white/[0.07] bg-white/[0.02] text-muted hover:text-white',
                    )}
                  >
                    <Icon className="mx-auto h-4 w-4" />
                    <span className="mt-1.5 block text-[10px] font-semibold">{index + 1}. {item.label}</span>
                  </button>
                );
              })}
            </nav>
          </div>
          <div className="min-h-[420px] p-6">{content()}</div>
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-white/[0.07] p-5">
            <Button variant="ghost" onClick={() => setStep((value) => Math.max(0, value - 1))} disabled={step === 0}>
              <ArrowLeft className="h-4 w-4" /> Previous
            </Button>
            <span className="text-xs text-muted">Step {step + 1} of {steps.length}</span>
            <Button variant="primary" onClick={() => setStep((value) => Math.min(steps.length - 1, value + 1))} disabled={step === steps.length - 1}>
              Next <ArrowRight className="h-4 w-4" />
            </Button>
          </div>
        </Panel>
      )}
    </div>
  );
}
