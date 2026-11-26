import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowRight, Bot, MessageSquareText, Send, ShieldAlert, Sparkles, Wrench } from 'lucide-react';
import { Badge, Button, EmptyState, ErrorState, Panel, Skeleton, StatusPill } from '../../components/ui';
import { RunPicker } from '../../components/RunPicker';
import { useAsync } from '../../hooks/useAsync';
import { STATIC_MODE, api } from '../../lib/api';
import { cx } from '../../lib/format';
import type { ChatResponse } from '../../types';

type Exchange = { question: string; response: ChatResponse };

export function PlaygroundPage() {
  const [params, setParams] = useSearchParams();
  const runId = params.get('run') ?? '';
  const [question, setQuestion] = useState('');
  const [exchanges, setExchanges] = useState<Exchange[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const detail = useAsync(() => (runId ? api.run(runId) : Promise.resolve(null)), [runId]);

  const suggestions = (detail.data?.evals?.cases ?? [])
    .map((item) => item.question)
    .filter(Boolean)
    .slice(0, 4);

  const selectRun = (nextRunId: string) => {
    setExchanges([]);
    setError('');
    const next = new URLSearchParams(params);
    if (nextRunId) next.set('run', nextRunId);
    else next.delete('run');
    setParams(next, { replace: true });
  };

  const ask = async (asked: string) => {
    const clean = asked.trim();
    if (STATIC_MODE) {
      setError('Live chat is disabled in the static Space. Run the API locally to ask the agent.');
      return;
    }
    if (!runId || !clean || loading) return;
    setLoading(true);
    setError('');
    try {
      const response = await api.chat(runId, clean);
      setExchanges((current) => [...current, { question: clean, response }]);
      setQuestion('');
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="mono-label">Agent playground</p>
          <h2 className="mt-1 text-2xl font-semibold tracking-tight text-white">Run the generated agent</h2>
          <p className="mt-1 text-sm text-muted">
            Questions call the existing runner. Answers, citations, refusal state and tool activity come from the agent response.
          </p>
        </div>
        <RunPicker value={runId} onChange={selectRun} label="Generated agent" />
      </div>

      {!runId ? (
        <EmptyState
          icon={<Bot className="h-5 w-5" />}
          title="Choose a run to start"
          description="Select a completed factory run or open a guided demo from the Demos workspace."
          action={<Link to="/app/runs" className="text-sm font-semibold text-forge-cyan hover:text-white">Browse runs →</Link>}
        />
      ) : detail.loading ? (
        <Panel><Skeleton className="h-24 w-full" /><Skeleton className="mt-4 h-40 w-full" /></Panel>
      ) : detail.error ? (
        <ErrorState message={detail.error} onRetry={detail.reload} />
      ) : !detail.data ? (
        <EmptyState title="Run unavailable" description="This run could not be loaded from persisted artifacts." />
      ) : (
        <div className="grid gap-5 xl:grid-cols-[0.78fr_1.22fr]">
          <div className="space-y-5">
            <Panel>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="mono-label">Loaded agent</p>
                  <h3 className="mt-1 text-lg font-semibold text-white">
                    {detail.data.agent?.agent_name ?? detail.data.run_id}
                  </h3>
                </div>
                <StatusPill status={detail.data.status} />
              </div>
              <p className="mt-3 font-mono text-[11px] text-muted">{detail.data.run_id}</p>
              <p className="mt-3 text-xs leading-6 text-muted">
                Final score {detail.data.final?.overall_score?.toFixed(3) ?? '—'} across {detail.data.final?.total_cases ?? 0} persisted evaluation cases.
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                <Badge tone="neutral">Model {detail.data.model || 'unknown'}</Badge>
                <Badge tone="neutral">Tools {detail.data.agent?.selected_tools?.length ?? 0}</Badge>
              </div>
              {detail.data.agent?.must_refuse?.length ? (
                <div className="mt-5 rounded-lg border border-forge-danger/20 bg-forge-danger/[0.05] p-3">
                  <p className="mono-label text-forge-danger">Refusal boundaries</p>
                  <ul className="mt-2 space-y-1.5 text-xs leading-5 text-red-100/80">
                    {detail.data.agent.must_refuse.map((topic) => <li key={topic}>• {topic}</li>)}
                  </ul>
                </div>
              ) : null}
            </Panel>

            <Panel>
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-forge-cyan" />
                <h3 className="text-sm font-semibold text-white">Questions from this run's evals</h3>
              </div>
              {suggestions.length ? (
                <div className="mt-4 space-y-2">
                  {suggestions.map((suggestion) => (
                    <button
                      key={suggestion}
                      type="button"
                      onClick={() => setQuestion(suggestion)}
                      className="w-full rounded-lg border border-white/[0.08] bg-white/[0.02] px-3 py-2.5 text-left text-xs leading-5 text-slate-300 transition-colors hover:border-forge-blue/30 hover:text-white"
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
              ) : (
                <p className="mt-3 text-xs text-muted">No evaluation questions were found in this run.</p>
              )}
            </Panel>

            <Panel>
              <h3 className="text-sm font-semibold text-white">Output contract</h3>
              <dl className="mt-3 space-y-2 text-xs">
                <div className="flex justify-between gap-4"><dt className="text-muted">Citations</dt><dd className="text-right text-slate-200">{detail.data.agent?.output_contract?.citation_format ?? '—'}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Max words</dt><dd className="text-slate-200">{detail.data.agent?.output_contract?.max_words ?? '—'}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Refusal phrase</dt><dd className="max-w-[60%] text-right text-slate-200">{detail.data.agent?.output_contract?.refusal_phrase ?? '—'}</dd></div>
              </dl>
            </Panel>
          </div>

          <div className="space-y-5">
            <Panel className="p-0">
              <div className="border-b border-white/[0.07] p-5">
                <form
                  onSubmit={(event) => {
                    event.preventDefault();
                    void ask(question);
                  }}
                >
                  <label className="block">
                    <span className="mono-label">Ask the agent</span>
                    <textarea
                      className="control mt-2 min-h-[104px] resize-y"
                      value={question}
                      onChange={(event) => setQuestion(event.target.value)}
                      placeholder="Ask a question covered by this agent's source documents…"
                    />
                  </label>
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                    <p className="text-[11px] text-muted">
                      {STATIC_MODE
                        ? 'Live runner is unavailable in the static Space. Evaluation questions below are real cases from the run.'
                        : "Uses the run's model and retrieved artifacts. No simulated responses."}
                    </p>
                    <Button type="submit" variant="primary" loading={loading} disabled={STATIC_MODE || !question.trim()}>
                      {loading ? 'Running agent…' : <><Send className="h-4 w-4" /> Ask agent</>}
                    </Button>
                  </div>
                </form>
                {error ? <div className="mt-4"><ErrorState message={error} /></div> : null}
              </div>

              <div className="max-h-[720px] space-y-5 overflow-y-auto p-5" aria-live="polite">
                {!exchanges.length ? (
                  <EmptyState
                    icon={<MessageSquareText className="h-5 w-5" />}
                    title="No questions yet"
                    description="Ask a question or select one from the generated evaluation cases."
                  />
                ) : (
                  exchanges.map((exchange, index) => {
                    const response = exchange.response;
                    return (
                      <article key={`${exchange.question}-${index}`} className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
                        <div className="flex items-start gap-3">
                          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-forge-blue/15 text-forge-cyan"><MessageSquareText className="h-3.5 w-3.5" /></span>
                          <p className="text-sm font-medium leading-6 text-slate-100">{exchange.question}</p>
                        </div>
                        <div className="mt-4 flex items-start gap-3 border-t border-white/[0.06] pt-4">
                          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-forge-violet/15 text-forge-violet"><Bot className="h-3.5 w-3.5" /></span>
                          <div className="min-w-0 flex-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="text-xs font-semibold text-white">{response.agent_name || 'Agent'}</span>
                              {response.refused ? <Badge tone="danger"><ShieldAlert className="h-3 w-3" /> Refused</Badge> : <Badge tone="success">Answered</Badge>}
                              {response.tool_used && response.tool_used !== 'none' ? <Badge tone="info"><Wrench className="h-3 w-3" /> {response.tool_used}</Badge> : null}
                              {response.error ? <Badge tone="danger">Runner error</Badge> : null}
                            </div>
                            <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-slate-200">{response.answer || response.error || 'No answer returned.'}</p>
                            {response.refusal_reason ? <p className="mt-2 text-xs leading-5 text-red-200/80">{response.refusal_reason}</p> : null}
                            {response.citations.length ? (
                              <div className="mt-3 flex flex-wrap gap-1.5">
                                {response.citations.map((citation) => (
                                  <span key={citation} className="rounded-md border border-forge-blue/20 bg-forge-blue/[0.07] px-2 py-1 font-mono text-[10px] text-blue-200">{citation}</span>
                                ))}
                              </div>
                            ) : null}
                            {response.retrieved_sources.length ? (
                              <details className="mt-3 text-xs">
                                <summary className="cursor-pointer text-muted">Retrieved sources ({response.retrieved_sources.length})</summary>
                                <ul className="mt-2 flex flex-wrap gap-1.5">
                                  {[...new Set(response.retrieved_sources)].map((source) => (
                                    <li key={source} className="font-mono text-[10px] text-slate-400">{source}</li>
                                  ))}
                                </ul>
                              </details>
                            ) : null}
                            {response.evidence_text ? (
                              <details className="mt-2 text-xs">
                                <summary className="cursor-pointer text-muted">Evidence supplied to the model</summary>
                                <pre className={cx('mt-2 max-h-52 overflow-auto whitespace-pre-wrap rounded-lg border border-white/[0.07] bg-ink-950/60 p-3 font-mono text-[10px] leading-5 text-slate-400')}>{response.evidence_text}</pre>
                              </details>
                            ) : null}
                            {Object.keys(response.tool_results ?? {}).length ? (
                              <details className="mt-2 text-xs">
                                <summary className="cursor-pointer text-muted">Tool results</summary>
                                <pre className="mt-2 max-h-52 overflow-auto whitespace-pre-wrap rounded-lg border border-white/[0.07] bg-ink-950/60 p-3 font-mono text-[10px] leading-5 text-slate-400">{JSON.stringify(response.tool_results, null, 2)}</pre>
                              </details>
                            ) : null}
                          </div>
                        </div>
                      </article>
                    );
                  })
                )}
              </div>
            </Panel>

            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/[0.08] bg-white/[0.02] px-4 py-3 text-xs text-muted">
              <span>Inspect the underlying evaluation and artifacts for this run.</span>
              {runId ? (
                <span className="flex flex-wrap gap-3">
                  <Link className="font-semibold text-forge-cyan hover:text-white" to={`/app/evaluation?run=${encodeURIComponent(runId)}`}>Evaluation <ArrowRight className="inline h-3 w-3" /></Link>
                  <Link className="font-semibold text-forge-cyan hover:text-white" to={`/app/artifacts?run=${encodeURIComponent(runId)}`}>Artifacts <ArrowRight className="inline h-3 w-3" /></Link>
                </span>
              ) : null}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
