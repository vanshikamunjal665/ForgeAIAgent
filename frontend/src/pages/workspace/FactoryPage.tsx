import { useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowLeft,
  ArrowRight,
  Check,
  CircleAlert,
  FileSpreadsheet,
  FileText,
  ListChecks,
  LoaderCircle,
  ScanSearch,
  Sparkles,
  Trash2,
  UploadCloud,
  Workflow,
} from 'lucide-react';
import { STATIC_MODE, api } from '../../lib/api';
import { useAsync } from '../../hooks/useAsync';
import { useJob } from '../../hooks/useJob';
import { bytes, cx, score } from '../../lib/format';
import { Badge, Button, ErrorState, Meter, Panel, StatusPill, panelClasses } from '../../components/ui';
import type { Preview } from '../../types';

const steps = [
  { title: 'Define agent', hint: 'Brief, audience, scope', icon: Sparkles },
  { title: 'Documents', hint: 'PDF, DOCX, CSV, TXT, MD', icon: FileText },
  { title: 'Intake', hint: 'Clarifying questions', icon: ListChecks },
  { title: 'Requirements', hint: 'Generated contract', icon: Workflow },
  { title: 'Groundability', hint: 'Evidence check', icon: ScanSearch },
  { title: 'Build', hint: 'Run the factory', icon: LoaderCircle },
  { title: 'Evaluation', hint: 'Live pipeline events', icon: Check },
  { title: 'Results', hint: 'Scorecard and report', icon: FileSpreadsheet },
];

const ACCEPTED = '.pdf,.docx,.csv,.txt,.md';

function StepHeader({ title, description }: { title: string; description: string }) {
  return (
    <div className="mb-6">
      <h2 className="text-xl font-semibold tracking-tight text-white">{title}</h2>
      <p className="mt-2 text-sm leading-6 text-muted">{description}</p>
    </div>
  );
}

export function FactoryPage() {
  const [step, setStep] = useState(0);
  const [brief, setBrief] = useState('');
  const [projectName, setProjectName] = useState('');
  const [files, setFiles] = useState<File[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [preview, setPreview] = useState<Preview | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [acknowledgedBlock, setAcknowledgedBlock] = useState(false);
  const [jobId, setJobId] = useState<string | null>(null);
  const [startError, setStartError] = useState('');
  const inputRef = useRef<HTMLInputElement>(null);
  const { job, error: jobError } = useJob(jobId);
  const runId = job?.result?.run_id ?? null;
  const detail = useAsync(() => (runId ? api.run(runId) : Promise.resolve(null)), [runId]);

  const questions = preview?.questions ?? [];
  const blocked = preview?.groundability?.status === 'BLOCKED';
  const canVisit = (index: number) => {
    if (index <= 1) return true;
    if (index <= 4) return Boolean(preview);
    if (index === 5) return Boolean(preview);
    if (index === 6) return Boolean(jobId);
    return Boolean(runId);
  };

  const addFiles = (incoming: FileList | null) => {
    if (!incoming) return;
    const candidates = Array.from(incoming);
    const accepted = candidates.filter((file) => /\.(pdf|docx|csv|txt|md)$/i.test(file.name));
    const oversized = accepted.filter((file) => file.size > 15 * 1024 * 1024);
    const next = [...files, ...accepted.filter((file) => file.size <= 15 * 1024 * 1024)];
    setFiles(next.slice(0, 20));
    if (oversized.length) setStartError(`${oversized.length} file(s) exceeded 15 MB and were skipped.`);
    else setStartError('');
  };

  const generatePreview = async () => {
    setPreviewLoading(true);
    setStartError('');
    try {
      const result = await api.preview(brief, files, answers, projectName);
      setPreview(result);
      setAnswers(Object.fromEntries(result.questions.map((question) => [question, ''])));
    } catch (reason) {
      setStartError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setPreviewLoading(false);
    }
  };

  const startFactory = async () => {
    if (!preview) return;
    setStartError('');
    try {
      const result = await api.startRun(preview.preview_id, answers);
      setJobId(result.job_id);
      setStep(6);
    } catch (reason) {
      setStartError(reason instanceof Error ? reason.message : String(reason));
    }
  };

  const reset = () => {
    setStep(0);
    setBrief('');
    setProjectName('');
    setFiles([]);
    setAnswers({});
    setPreview(null);
    setJobId(null);
    setAcknowledgedBlock(false);
    setStartError('');
  };

  const status = job?.status ?? 'idle';
  const busyRun = status === 'queued' || status === 'running';

  const content = useMemo(() => {
    switch (step) {
      case 0:
        return (
          <div>
            <StepHeader title="Define the agent" description="Describe what the agent must answer, who uses it, the expected tone and what it must refuse. The intake stage derives structured requirements from this brief." />
            <div className="grid gap-4">
              <label className="block">
                <span className="mono-label">Agent brief *</span>
                <textarea
                  className="control mt-2 min-h-[160px] resize-y"
                  value={brief}
                  onChange={(event) => setBrief(event.target.value)}
                  placeholder="Build a procurement assistant that answers from the supplied catalogue and policy documents, labels stock as a dated snapshot, and refuses legal advice..."
                />
              </label>
              <div className="grid gap-4 sm:grid-cols-2">
                <label className="block">
                  <span className="mono-label">Project name (optional)</span>
                  <input className="control mt-2" value={projectName} onChange={(event) => setProjectName(event.target.value)} placeholder="Northline Spares Assistant" />
                </label>
                <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4 text-xs leading-6 text-muted">
                  Keep the brief specific. Unsupported topics are not silently dropped — the guard records them as refusal boundaries.
                </div>
              </div>
              <div className="flex justify-end">
                <Button variant="primary" disabled={!brief.trim()} onClick={() => setStep(1)}>
                  Continue to documents <ArrowRight className="h-4 w-4" />
                </Button>
              </div>
            </div>
          </div>
        );

      case 1:
        return (
          <div>
            <StepHeader title="Upload source documents" description="These files become the agent's evidence. Up to 20 files of 15 MB each; PDF, DOCX, CSV, TXT and Markdown are accepted." />
            <div
              className="rounded-xl border border-dashed border-white/15 bg-white/[0.015] p-8 text-center"
              onDragOver={(event) => event.preventDefault()}
              onDrop={(event) => {
                event.preventDefault();
                addFiles(event.dataTransfer.files);
              }}
            >
              <UploadCloud className="mx-auto h-7 w-7 text-forge-cyan" aria-hidden />
              <p className="mt-3 text-sm font-semibold text-white">Drop documents here</p>
              <p className="mt-1 text-xs text-muted">or choose files from your machine</p>
              <input ref={inputRef} type="file" multiple accept={ACCEPTED} className="sr-only" onChange={(event) => addFiles(event.target.files)} aria-label="Upload documents" />
              <Button className="mt-5" onClick={() => inputRef.current?.click()}>Choose files</Button>
            </div>
            {files.length ? (
              <ul className="mt-5 space-y-2">
                {files.map((file, index) => (
                  <li key={`${file.name}-${index}`} className="flex items-center gap-3 rounded-lg border border-white/[0.08] bg-white/[0.02] px-4 py-3">
                    <FileText className="h-4 w-4 text-muted" aria-hidden />
                    <span className="min-w-0 flex-1 truncate text-sm text-slate-200">{file.name}</span>
                    <span className="font-mono text-[11px] text-muted">{bytes(file.size)}</span>
                    <button type="button" className="rounded-md p-1.5 text-muted hover:bg-white/[0.06] hover:text-red-200" aria-label={`Remove ${file.name}`} onClick={() => setFiles((current) => current.filter((_, i) => i !== index))}>
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-4 text-xs text-forge-warning">No documents selected. The factory requires at least one usable document.</p>
            )}
            {startError ? <div className="mt-4"><ErrorState message={startError} /></div> : null}
            <div className="mt-6 flex justify-between">
              <Button variant="ghost" onClick={() => setStep(0)}><ArrowLeft className="h-4 w-4" /> Brief</Button>
              <Button variant="primary" disabled={!files.length} onClick={() => setStep(2)}>Continue to intake <ArrowRight className="h-4 w-4" /></Button>
            </div>
          </div>
        );

      case 2:
        return (
          <div>
            <StepHeader title="Intake interview" description="The engine generates clarifying questions from your brief and document inventory. Answer them before building; the final run regenerates requirements with your answers." />
            {!preview ? (
              <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-6 text-center">
                <ListChecks className="mx-auto h-6 w-6 text-forge-cyan" aria-hidden />
                <p className="mt-3 text-sm text-slate-200">Analyse the brief with the real intake and groundability stages.</p>
                <Button variant="primary" className="mt-5" loading={previewLoading} disabled={STATIC_MODE || !brief.trim() || !files.length} onClick={generatePreview}>
                  {previewLoading ? 'Analysing…' : 'Generate questions'}
                </Button>
                {STATIC_MODE ? <p className="mt-3 text-xs text-amber-200/80">Live intake is unavailable in the static Space.</p> : null}
              </div>
            ) : (
              <>
                <div className="mb-4 flex items-center justify-between gap-3">
                  <Badge tone="info">{questions.length} / 5 questions</Badge>
                  <span className="text-xs text-muted">Editable answers</span>
                </div>
                <div className="space-y-4">
                  {!questions.length ? (
                    <p className="rounded-lg border border-white/[0.08] bg-white/[0.02] p-4 text-sm text-muted">This brief needed no clarifying questions. Continue to requirements.</p>
                  ) : questions.map((question, index) => (
                    <label key={question} className="block">
                      <span className="text-sm font-medium text-slate-200">{index + 1}. {question}</span>
                      <textarea
                        className="control mt-2 min-h-[72px] resize-y"
                        value={answers[question] ?? ''}
                        onChange={(event) => setAnswers((current) => ({ ...current, [question]: event.target.value }))}
                        placeholder="Your answer"
                      />
                    </label>
                  ))}
                </div>
                <div className="mt-6 flex justify-between">
                  <Button variant="ghost" onClick={() => setStep(1)}><ArrowLeft className="h-4 w-4" /> Documents</Button>
                  <Button variant="primary" onClick={() => setStep(3)}>Review requirements <ArrowRight className="h-4 w-4" /></Button>
                </div>
              </>
            )}
          </div>
        );

      case 3:
        return (
          <div>
            <StepHeader title="Generated requirements" description="This is the structured contract the engine produced: scope, audience, tone, must-answer topics, refusal boundaries and any evidence gaps." />
            {!preview ? <p className="text-sm text-muted">Run intake first.</p> : (
              <>
                <div className="grid gap-3 sm:grid-cols-2">
                  {[
                    ['Project', preview.requirements.project_name],
                    ['Audience', preview.requirements.audience],
                    ['Tone', preview.requirements.tone],
                    ['Documents', preview.documents.map((doc) => doc.filename).join(', ') || '—'],
                  ].map(([label, value]) => (
                    <div key={label} className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
                      <p className="mono-label">{label}</p>
                      <p className="mt-1.5 text-sm text-slate-200">{value || '—'}</p>
                    </div>
                  ))}
                </div>
                <div className="mt-4 rounded-xl border border-white/[0.08] bg-white/[0.02] p-5">
                  <p className="mono-label">Scope</p>
                  <p className="mt-2 text-sm leading-6 text-slate-200">{preview.requirements.scope}</p>
                </div>
                <div className="mt-4 grid gap-4 md:grid-cols-2">
                  <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-5">
                    <p className="mono-label">Must answer</p>
                    <ul className="mt-3 space-y-2 text-sm text-slate-200">
                      {preview.requirements.must_answer.map((topic) => <li key={topic.topic}>• {topic.topic}</li>)}
                    </ul>
                  </div>
                  <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-5">
                    <p className="mono-label">Must refuse</p>
                    <ul className="mt-3 space-y-2 text-sm text-slate-200">
                      {preview.requirements.must_refuse.map((topic) => <li key={topic}>• {topic}</li>)}
                    </ul>
                  </div>
                </div>
                {preview.requirements.limitations.length ? (
                  <div className="mt-4 rounded-xl border border-forge-warning/25 bg-forge-warning/[0.05] p-5 text-xs leading-6 text-amber-100/85">
                    <p className="mono-label text-forge-warning">Recorded limitations</p>
                    <ul className="mt-2 list-disc space-y-1 pl-4">{preview.requirements.limitations.map((item) => <li key={item}>{item}</li>)}</ul>
                  </div>
                ) : null}
                <div className="mt-6 flex justify-between">
                  <Button variant="ghost" onClick={() => setStep(2)}><ArrowLeft className="h-4 w-4" /> Intake</Button>
                  <Button variant="primary" onClick={() => setStep(4)}>Check groundability <ArrowRight className="h-4 w-4" /></Button>
                </div>
              </>
            )}
          </div>
        );

      case 4:
        return (
          <div>
            <StepHeader title="Groundability assessment" description="Each must-answer topic is checked against retrieved evidence. Unsupported topics are converted into explicit refusal boundaries by the engine." />
            {!preview ? <p className="text-sm text-muted">Run intake first.</p> : (
              <>
                <div className="flex flex-wrap items-center gap-3">
                  <StatusPill status={preview.groundability.status} />
                  <span className="text-sm text-muted">{preview.groundability.evidence_matrix.length} topic(s) assessed</span>
                </div>
                {blocked ? (
                  <div className="mt-4 flex items-start gap-3 rounded-xl border border-forge-danger/30 bg-forge-danger/[0.07] p-4 text-sm text-red-100">
                    <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" />
                    <div>
                      <p className="font-semibold">Unsupported topics detected</p>
                      <p className="mt-1 leading-6 text-red-200/80">{preview.groundability.unsupported_topics.join('; ') || 'See evidence matrix.'}</p>
                      <p className="mt-1 leading-6 text-red-200/80">The run will continue with these topics explicitly refused. Nothing is silently invented.</p>
                    </div>
                  </div>
                ) : null}
                <div className="mt-5 space-y-2">
                  {preview.groundability.evidence_matrix.map((item) => (
                    <div key={item.topic} className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-sm font-medium text-slate-200">{item.topic}</span>
                        <Badge tone={item.supported ? 'success' : 'danger'}>{item.supported ? 'Supported' : 'Unsupported'}</Badge>
                      </div>
                      <p className="mt-2 font-mono text-[10px] text-muted">{item.best_doc_id || 'no source'} · {item.best_chunk_id || 'no chunk'} · score {item.score.toFixed(3)}</p>
                      {item.excerpt ? <p className="mt-2 line-clamp-2 text-xs leading-5 text-muted">{item.excerpt}</p> : null}
                    </div>
                  ))}
                </div>
                <div className="mt-6 flex justify-between">
                  <Button variant="ghost" onClick={() => setStep(3)}><ArrowLeft className="h-4 w-4" /> Requirements</Button>
                  <Button variant="primary" onClick={() => setStep(5)}>Build agent <ArrowRight className="h-4 w-4" /></Button>
                </div>
              </>
            )}
          </div>
        );

      case 5:
        return (
          <div>
            <StepHeader title="Build the agent" description="This starts the real factory run. Pipeline events below are emitted by the engine itself — no simulated progress." />
            <Panel className="space-y-4">
              <div className="grid gap-3 sm:grid-cols-3">
                <div><p className="mono-label">Brief</p><p className="mt-1 line-clamp-2 text-sm text-slate-200">{brief}</p></div>
                <div><p className="mono-label">Documents</p><p className="mt-1 text-sm text-slate-200">{files.length}</p></div>
                <div><p className="mono-label">Answers</p><p className="mt-1 text-sm text-slate-200">{Object.values(answers).filter((value) => value.trim()).length} provided</p></div>
              </div>
              {blocked ? (
                <label className="flex items-start gap-3 rounded-xl border border-forge-warning/30 bg-forge-warning/[0.05] p-4 text-sm text-amber-100">
                  <input type="checkbox" className="mt-0.5 accent-forge-warning" checked={acknowledgedBlock} onChange={(event) => setAcknowledgedBlock(event.target.checked)} />
                  <span>I understand this brief has unsupported topics that will become refusal boundaries.</span>
                </label>
              ) : null}
              {startError ? <ErrorState message={startError} /> : null}
              {busyRun ? (
                <div className="rounded-xl border border-forge-blue/25 bg-forge-blue/[0.06] p-4 text-sm text-blue-100">
                  Factory run in progress. Open <strong>Evaluation</strong> to follow real events.
                </div>
              ) : null}
              {STATIC_MODE ? <p className="mb-3 text-xs text-amber-200/80">Live factory runs are unavailable in the static Space.</p> : null}
              <div className="flex justify-between">
                <Button variant="ghost" onClick={() => setStep(4)}><ArrowLeft className="h-4 w-4" /> Groundability</Button>
                <Button variant="primary" loading={busyRun} disabled={STATIC_MODE || !preview || (blocked && !acknowledgedBlock)} onClick={startFactory}>
                  {busyRun ? 'Starting…' : 'Start factory run'}
                </Button>
              </div>
            </Panel>
          </div>
        );

      case 6:
        return (
          <div>
            <StepHeader title="Evaluation in progress" description="Each event below is recorded by FactoryPipeline as the engine runs intake, ingestion, generation, judging and optimization." />
            {!job ? <p className="text-sm text-muted">Waiting for the run to start…</p> : (
              <>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <StatusPill status={job.status} />
                  {job.events.length ? <Badge tone="info">{job.events[job.events.length - 1].stage}</Badge> : null}
                </div>
                {job.events.length ? (
                  <div className="mt-5">
                    <Meter value={(job.events[job.events.length - 1].percent ?? 0) / 100} label="Engine-reported progress" />
                  </div>
                ) : null}
                {jobError ? <div className="mt-4"><ErrorState message={jobError} /></div> : null}
                {job.status === 'failed' ? <div className="mt-4"><ErrorState message={job.error || 'The factory run failed.'} /></div> : null}
                <ol className="mt-6 space-y-2">
                  {job.events.map((event, index) => (
                    <li key={`${event.stage}-${index}`} className="flex flex-wrap items-center gap-3 rounded-lg border border-white/[0.07] bg-white/[0.02] px-4 py-3">
                      <span className="font-mono text-[10px] text-forge-cyan">{String(event.percent).padStart(3, '0')}%</span>
                      <span className="text-xs font-semibold uppercase tracking-wide text-slate-200">{event.stage}</span>
                      <span className="text-xs text-muted">{event.message}</span>
                    </li>
                  ))}
                </ol>
                {job.result ? (
                  <div className="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-forge-success/25 bg-forge-success/[0.06] p-4">
                    <div>
                      <p className="text-sm font-semibold text-emerald-100">Run {job.result.run_id} completed</p>
                      <p className="mt-1 text-xs text-emerald-200/70">Final score {score(job.result.final_score)} · {job.result.cases} cases · {job.result.iterations} iterations</p>
                    </div>
                    <Button variant="primary" onClick={() => setStep(7)}>View results <ArrowRight className="h-4 w-4" /></Button>
                  </div>
                ) : null}
              </>
            )}
          </div>
        );

      case 7:
        return (
          <div>
            <StepHeader title="Final results" description="Scores, agent definition, report and artifacts are read from the run directory written by the engine." />
            {!runId ? <p className="text-sm text-muted">No completed run is attached yet.</p> : detail.loading ? (
              <p className="text-sm text-muted">Loading persisted artifacts…</p>
            ) : detail.error ? (
              <ErrorState message={detail.error} onRetry={detail.reload} />
            ) : !detail.data ? (
              <p className="text-sm text-muted">Artifacts are unavailable.</p>
            ) : (
              <>
                <div className="flex flex-wrap items-center gap-3">
                  <StatusPill status={detail.data.status} />
                  <Badge tone="neutral">{detail.data.agent?.agent_name ?? 'Agent'}</Badge>
                  <span className="font-mono text-xs text-muted">{runId}</span>
                </div>
                <div className="mt-5 grid gap-4 sm:grid-cols-3">
                  <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-5"><p className="mono-label">Final score</p><p className="mt-1 text-3xl font-semibold text-white">{score(detail.data.final?.overall_score)}</p></div>
                  <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-5"><p className="mono-label">Passed</p><p className="mt-1 text-3xl font-semibold text-forge-success">{detail.data.final?.passed_cases ?? 0}<span className="text-base text-muted">/{detail.data.final?.total_cases ?? 0}</span></p></div>
                  <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-5"><p className="mono-label">Iterations</p><p className="mt-1 text-3xl font-semibold text-white">{detail.data.iterations.length}</p></div>
                </div>
                <div className="mt-5 flex flex-wrap gap-3">
                  <Link to={`/app/evaluation?run=${encodeURIComponent(runId)}`} className="inline-flex items-center gap-2 rounded-lg border border-white/12 bg-white/[0.045] px-4 py-2.5 text-sm font-semibold text-slate-100 hover:bg-white/[0.08]">Open evaluation</Link>
                  <Link to={`/app/playground?run=${encodeURIComponent(runId)}`} className="inline-flex items-center gap-2 rounded-lg border border-white/12 bg-white/[0.045] px-4 py-2.5 text-sm font-semibold text-slate-100 hover:bg-white/[0.08]">Test in playground</Link>
                  <Link to={`/app/artifacts?run=${encodeURIComponent(runId)}`} className="inline-flex items-center gap-2 rounded-lg border border-white/12 bg-white/[0.045] px-4 py-2.5 text-sm font-semibold text-slate-100 hover:bg-white/[0.08]">Inspect artifacts</Link>
                </div>
                <details className="mt-5 rounded-xl border border-white/[0.08] bg-white/[0.02] p-5">
                  <summary className="cursor-pointer text-sm font-semibold text-white">Final report (Markdown from artifact)</summary>
                  <pre className="mt-4 max-h-96 overflow-auto whitespace-pre-wrap font-mono text-[11px] leading-5 text-slate-300">{detail.data.report}</pre>
                </details>
              </>
            )}
            <div className="mt-7 flex justify-between">
              <Button variant="ghost" onClick={() => setStep(6)}><ArrowLeft className="h-4 w-4" /> Events</Button>
              <Button variant="secondary" onClick={reset}>Start another run</Button>
            </div>
          </div>
        );

      default:
        return null;
    }
  }, [step, brief, projectName, files, answers, preview, previewLoading, startError, job, jobError, runId, detail, acknowledgedBlock, busyRun]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="mono-label">Agent factory</p>
          <h2 className="mt-1 text-2xl font-semibold tracking-tight text-white">Guided build workflow</h2>
          <p className="mt-1 text-sm text-muted">Eight steps backed by the existing ForgeAI pipeline.</p>
        </div>
        <Badge tone={preview ? 'success' : 'neutral'}>{preview ? 'Preview loaded' : 'Not started'}</Badge>
      </div>

      <nav className="grid grid-cols-4 gap-2 lg:grid-cols-8" aria-label="Factory steps">
        {steps.map((item, index) => {
          const Icon = item.icon;
          const active = step === index;
          const available = canVisit(index);
          return (
            <button
              key={item.title}
              type="button"
              disabled={!available}
              onClick={() => setStep(index)}
              aria-current={active ? 'step' : undefined}
              className={cx(
                'rounded-xl border px-2 py-3 text-left transition-colors',
                active ? 'border-forge-cyan/45 bg-forge-blue/[0.12]' : 'border-white/[0.08] bg-white/[0.02] hover:border-white/20',
                !available && 'cursor-not-allowed opacity-40',
              )}
            >
              <Icon className={cx('h-4 w-4', active ? 'text-forge-cyan' : 'text-muted')} aria-hidden />
              <p className="mt-2 truncate text-[11px] font-semibold text-slate-200">{index + 1}. {item.title}</p>
              <p className="hidden truncate text-[10px] text-muted xl:block">{item.hint}</p>
            </button>
          );
        })}
      </nav>

      <div className={cx(panelClasses, 'p-6 sm:p-8')}>{content}</div>
    </div>
  );
}
