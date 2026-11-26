import { useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowRight, CheckCircle2, CircleAlert, FlaskConical, Undo2 } from 'lucide-react';
import { Badge, Button, EmptyState, ErrorState, Meter, Panel, Skeleton, Stat, StatusPill } from '../../components/ui';
import { RunPicker } from '../../components/RunPicker';
import { useAsync } from '../../hooks/useAsync';
import { api } from '../../lib/api';
import { cx, dateTime, percent, score } from '../../lib/format';
import type { CaseResult, IterationLog } from '../../types';

type Filter = 'all' | 'passed' | 'failed';

function categoryStats(cases: CaseResult[]) {
  const groups = new Map<string, CaseResult[]>();
  cases.forEach((item) => groups.set(item.category, [...(groups.get(item.category) ?? []), item]));
  return [...groups.entries()]
    .map(([category, items]) => ({
      category,
      total: items.length,
      passed: items.filter((item) => item.passed).length,
      mean: items.reduce((sum, item) => sum + item.final_score, 0) / (items.length || 1),
    }))
    .sort((a, b) => a.category.localeCompare(b.category));
}

function IterationCard({ iteration }: { iteration: IterationLog }) {
  const improved = iteration.score_after > iteration.score_before;
  const neutral = iteration.score_after === iteration.score_before;
  return (
    <details className="group rounded-xl border border-white/[0.08] bg-white/[0.02] p-4" open={undefined}>
      <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-3">
        <span className="flex items-center gap-2">
          <Badge tone={improved ? 'success' : neutral ? 'warning' : 'danger'}>
            Iteration {iteration.iteration}
          </Badge>
          <span className="text-sm font-medium text-slate-200">
            {improved ? 'Score improved' : neutral ? 'No score change' : 'Score regressed'}
          </span>
        </span>
        <span className="font-mono text-xs text-muted">
          {score(iteration.score_before)} → {score(iteration.score_after)}
        </span>
      </summary>
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <div>
          <p className="mono-label">Classified failures</p>
          <div className="mt-2 space-y-2">
            {iteration.failures.length ? iteration.failures.map((failure) => (
              <div key={failure.case_id} className="rounded-lg border border-white/[0.07] bg-ink-950/40 p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-xs text-slate-200">{failure.case_id}</span>
                  <Badge tone="neutral">{failure.category || 'unknown'}</Badge>
                </div>
                <p className="mt-2 text-xs leading-5 text-muted">{failure.evidence}</p>
                {failure.llm_diagnosis ? <p className="mt-1.5 text-xs leading-5 text-slate-400">{failure.llm_diagnosis}</p> : null}
              </div>
            )) : <p className="text-xs text-muted">No classified failures recorded.</p>}
          </div>
        </div>
        <div>
          <p className="mono-label">Patches applied</p>
          <div className="mt-2 space-y-2">
            {iteration.changes.length ? iteration.changes.map((change, index) => (
              <div key={`${change.target}-${index}`} className="rounded-lg border border-white/[0.07] bg-ink-950/40 p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-200">{change.kind}</span>
                  <span className="font-mono text-[10px] text-muted">{change.target}</span>
                </div>
                <p className="mt-2 text-xs leading-5 text-muted">{change.why}</p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {change.addressed_case_ids.slice(0, 8).map((caseId) => (
                    <span key={caseId} className="rounded border border-white/[0.08] px-1.5 py-0.5 font-mono text-[10px] text-slate-400">{caseId}</span>
                  ))}
                  {change.addressed_case_ids.length > 8 ? <span className="text-[10px] text-muted">+{change.addressed_case_ids.length - 8}</span> : null}
                </div>
              </div>
            )) : <p className="text-xs text-muted">No patch applied in this iteration.</p>}
          </div>
        </div>
      </div>
      <p className="mt-4 border-t border-white/[0.06] pt-3 text-xs leading-5 text-muted">
        <Undo2 className="mr-1.5 inline h-3 w-3" />{iteration.stop_reason || 'No stop reason recorded'} · {dateTime(iteration.timestamp)}
      </p>
    </details>
  );
}

export function EvaluationPage() {
  const [params, setParams] = useSearchParams();
  const runId = params.get('run') ?? '';
  const [filter, setFilter] = useState<Filter>('all');
  const [category, setCategory] = useState('all');
  const detail = useAsync(() => (runId ? api.run(runId) : Promise.resolve(null)), [runId]);

  const cases = detail.data?.final?.cases ?? [];
  const categories = useMemo(() => categoryStats(cases), [cases]);
  const visibleCases = cases.filter((item) => {
    const statusOk = filter === 'all' || (filter === 'passed' ? item.passed : !item.passed);
    const categoryOk = category === 'all' || item.category === category;
    return statusOk && categoryOk;
  });

  const selectRun = (next: string) => {
    const nextParams = new URLSearchParams(params);
    if (next) nextParams.set('run', next);
    else nextParams.delete('run');
    setParams(nextParams, { replace: true });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="mono-label">Evaluation workspace</p>
          <h2 className="mt-1 text-2xl font-semibold tracking-tight text-white">Case-level evidence and iteration history</h2>
          <p className="mt-1 text-sm text-muted">Scores below are read from initial and final scorecard artifacts.</p>
        </div>
        <RunPicker value={runId} onChange={selectRun} label="Run to inspect" />
      </div>

      {!runId ? (
        <EmptyState
          icon={<FlaskConical className="h-5 w-5" />}
          title="Select a run to inspect"
          description="Choose a persisted factory run to see its scorecard, failed cases and optimizer history."
          action={<Link to="/app/runs" className="text-sm font-semibold text-forge-cyan hover:text-white">Browse run history →</Link>}
        />
      ) : detail.loading ? (
        <Panel><Skeleton className="h-24 w-full" /><Skeleton className="mt-4 h-64 w-full" /></Panel>
      ) : detail.error ? (
        <ErrorState message={detail.error} onRetry={detail.reload} />
      ) : !detail.data ? (
        <EmptyState title="Run unavailable" description="This run could not be loaded." />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Stat label="Initial score" value={score(detail.data.initial?.overall_score)} hint="Before optimization" />
            <Stat label="Final score" value={score(detail.data.final?.overall_score)} hint="Persisted final scorecard" tone="accent" />
            <Stat label="Passed cases" value={`${detail.data.final?.passed_cases ?? 0} / ${detail.data.final?.total_cases ?? 0}`} hint="Hybrid judged" tone="success" />
            <Stat label="Iterations" value={detail.data.iterations.length} hint="Critic–optimizer runs" />
          </div>

          <Panel>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="mono-label">Run</p>
                <h3 className="mt-1 font-mono text-sm text-white">{detail.data.run_id}</h3>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <StatusPill status={detail.data.status} />
                <Badge tone="neutral">{detail.data.agent?.agent_name ?? 'Agent'}</Badge>
              </div>
            </div>
            {detail.data.final?.validation_note ? (
              <p className="mt-4 rounded-lg border border-white/[0.07] bg-white/[0.02] p-3 text-xs leading-5 text-muted">{detail.data.final.validation_note}</p>
            ) : null}
            <div className="mt-5 grid gap-4 lg:grid-cols-2">
              <div>
                <p className="mono-label">Category performance</p>
                <div className="mt-3 space-y-3">
                  {categories.map((item) => (
                    <div key={item.category}>
                      <div className="flex justify-between text-xs">
                        <span className="font-mono text-slate-300">{item.category}</span>
                        <span className="text-muted">{item.passed}/{item.total} · mean {score(item.mean)}</span>
                      </div>
                      <div className="mt-1.5"><Meter value={item.mean} /></div>
                    </div>
                  ))}
                </div>
              </div>
              <div>
                <p className="mono-label">Scorecard metrics</p>
                <dl className="mt-3 space-y-1.5">
                  {Object.entries(detail.data.final?.metrics ?? {}).map(([key, value]) => (
                    <div key={key} className="flex justify-between gap-4 text-xs">
                      <dt className="font-mono text-muted">{key}</dt>
                      <dd className="font-mono text-slate-200">{typeof value === 'number' ? value.toFixed(4) : String(value)}</dd>
                    </div>
                  ))}
                </dl>
                <div className="mt-4 space-y-2 text-xs">
                  <div className="flex justify-between"><span className="text-muted">Deterministic score</span><span className="text-slate-200">{score(detail.data.final?.deterministic_score)}</span></div>
                  <div className="flex justify-between"><span className="text-muted">LLM score</span><span className="text-slate-200">{score(detail.data.final?.llm_score)}</span></div>
                  <div className="flex justify-between"><span className="text-muted">Improvement</span><span className={cx('font-semibold', (detail.data.final?.overall_score ?? 0) > (detail.data.initial?.overall_score ?? 0) ? 'text-forge-success' : 'text-forge-warning')}>{((detail.data.final?.overall_score ?? 0) - (detail.data.initial?.overall_score ?? 0)).toFixed(4)}</span></div>
                </div>
              </div>
            </div>
          </Panel>

          <Panel>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="mono-label">Case results</p>
                <h3 className="mt-1 text-base font-semibold text-white">{visibleCases.length} shown</h3>
              </div>
              <div className="flex flex-wrap gap-2">
                <select className="control w-auto py-1.5 text-xs" value={category} onChange={(event) => setCategory(event.target.value)} aria-label="Filter by category">
                  <option value="all">All categories</option>
                  {categories.map((item) => <option key={item.category} value={item.category}>{item.category}</option>)}
                </select>
                <div className="flex rounded-lg border border-white/[0.1] p-0.5">
                  {(['all', 'passed', 'failed'] as Filter[]).map((value) => (
                    <button
                      key={value}
                      type="button"
                      onClick={() => setFilter(value)}
                      className={cx('rounded-md px-2.5 py-1 text-xs font-medium capitalize', filter === value ? 'bg-forge-blue/20 text-white' : 'text-muted hover:text-white')}
                    >
                      {value}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {!visibleCases.length ? (
              <div className="mt-4"><EmptyState title="No cases match" description="Adjust the filters to see more case results." /></div>
            ) : (
              <div className="mt-4 space-y-2">
                {visibleCases.map((item) => (
                  <details key={item.case_id} className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-4">
                    <summary className="flex cursor-pointer flex-wrap items-center gap-3">
                      <span className="font-mono text-xs text-forge-cyan">{item.case_id}</span>
                      {item.passed ? <CheckCircle2 className="h-4 w-4 text-forge-success" /> : <CircleAlert className="h-4 w-4 text-forge-danger" />}
                      <span className="min-w-[260px] flex-1 text-sm text-slate-200">{item.question}</span>
                      <Badge tone="neutral">{item.category}</Badge>
                      <span className="font-mono text-xs text-white">{score(item.final_score)}</span>
                    </summary>
                    <div className="mt-4 grid gap-4 lg:grid-cols-2">
                      <div>
                        <p className="mono-label">Agent answer</p>
                        <p className="mt-2 whitespace-pre-wrap text-xs leading-6 text-slate-300">{item.answer || 'No answer recorded.'}</p>
                        <div className="mt-3 flex flex-wrap gap-1.5">
                          {item.citations.map((citation) => <span key={citation} className="rounded border border-forge-blue/20 bg-forge-blue/[0.06] px-2 py-0.5 font-mono text-[10px] text-blue-200">{citation}</span>)}
                        </div>
                      </div>
                      <div className="space-y-2 text-xs">
                        <div className="flex justify-between"><span className="text-muted">Deterministic</span><span className="font-mono text-slate-200">{item.deterministic_score.toFixed(3)}</span></div>
                        <div className="flex justify-between"><span className="text-muted">LLM judge</span><span className="font-mono text-slate-200">{item.llm_score?.toFixed(3) ?? '—'}</span></div>
                        <div className="flex justify-between"><span className="text-muted">Fact coverage</span><span className="font-mono text-slate-200">{percent(item.fact_coverage)}</span></div>
                        <div className="flex justify-between"><span className="text-muted">Grounded</span><span className={item.grounded ? 'text-forge-success' : 'text-forge-danger'}>{String(item.grounded)}</span></div>
                        <div className="flex justify-between"><span className="text-muted">Refusal correct</span><span className={item.refusal_correct ? 'text-forge-success' : 'text-forge-danger'}>{String(item.refusal_correct)}</span></div>
                        <div className="flex justify-between"><span className="text-muted">Contract valid</span><span className={item.contract_valid ? 'text-forge-success' : 'text-forge-danger'}>{String(item.contract_valid)}</span></div>
                        {item.issues.length ? <p className="rounded-lg border border-forge-warning/20 bg-forge-warning/[0.05] p-2 text-amber-100/80">{item.issues.join(' · ')}</p> : null}
                        {item.judge_notes ? <p className="text-muted">{item.judge_notes}</p> : null}
                      </div>
                    </div>
                  </details>
                ))}
              </div>
            )}
          </Panel>

          <Panel>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="mono-label">Critic–optimizer</p>
                <h3 className="mt-1 text-base font-semibold text-white">Iteration log</h3>
              </div>
              <Link to={`/app/artifacts?run=${encodeURIComponent(runId)}`} className="inline-flex items-center gap-1.5 text-xs font-semibold text-forge-cyan hover:text-white">Open artifacts <ArrowRight className="h-3.5 w-3.5" /></Link>
            </div>
            <div className="mt-4 space-y-3">
              {detail.data.iterations.length ? detail.data.iterations.map((iteration) => <IterationCard key={iteration.iteration} iteration={iteration} />) : <p className="text-sm text-muted">No optimization iterations were recorded for this run.</p>}
            </div>
          </Panel>

          <div className="flex flex-wrap justify-end gap-3">
            <Button onClick={() => selectRun('')}>Choose another run</Button>
            <Link to={`/app/playground?run=${encodeURIComponent(runId)}`} className="inline-flex items-center gap-2 rounded-lg bg-gradient-to-r from-forge-blue to-forge-cyan px-4 py-2.5 text-sm font-semibold text-[#04111f] hover:brightness-110">Test this agent <ArrowRight className="h-4 w-4" /></Link>
          </div>
        </>
      )}
    </div>
  );
}
