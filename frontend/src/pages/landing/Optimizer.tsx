import { ArrowRight, Repeat2, Undo2 } from 'lucide-react';
import { Badge, SectionHeading, panelClasses } from './shared';
import { useDemoRuns } from '../../hooks/useDemoRuns';
import { score } from '../../lib/format';

const loop = [
  { label: 'Evaluate', detail: 'Score every case against the contract.' },
  { label: 'Classify', detail: 'Retrieval, prompt, grounding, refusal or contract.' },
  { label: 'Patch', detail: 'Append a narrow instruction or adjust retrieval.' },
  { label: 'Re-evaluate', detail: 'Keep the change only if the score improves.' },
];

export function Optimizer() {
  const { details } = useDemoRuns();
  const withIterations = Object.values(details).filter((detail) => detail.iterations?.length);
  const detail = withIterations[0];

  return (
    <section className="border-y border-white/[0.06] bg-ink-900/40">
      <div className="mx-auto max-w-7xl px-5 py-24 sm:px-8">
        <SectionHeading
          eyebrow="Critic–optimizer"
          title={<>A feedback loop that can <span className="text-forge-violet">admit a patch failed.</span></>}
          description="Targeted fixes are logged, scored and reverted when they regress the agent. The loop is capped at three iterations."
        />
        <div className="mt-12 grid gap-5 lg:grid-cols-[1fr_1.05fr]">
          <div className={`${panelClasses} relative overflow-hidden p-6`}>
            <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-forge-violet/50 to-transparent" aria-hidden />
            <div className="grid gap-3 sm:grid-cols-2">
              {loop.map((step, index) => (
                <div key={step.label} className="rounded-xl border border-white/[0.08] bg-white/[0.025] p-4">
                  <p className="mono-label">Step {index + 1}</p>
                  <h4 className="mt-2 text-sm font-semibold text-white">{step.label}</h4>
                  <p className="mt-1.5 text-xs leading-5 text-muted">{step.detail}</p>
                </div>
              ))}
            </div>
            <div className="mt-5 flex flex-wrap items-center gap-3 text-xs text-muted">
              <Repeat2 className="h-4 w-4 text-forge-violet" />
              <span>Repeat until target score, exhausted budget, or no improvement.</span>
              <Badge tone="neutral"><Undo2 className="h-3 w-3" /> regression guard</Badge>
            </div>
          </div>
          <div className={`${panelClasses} overflow-hidden`}>
            <div className="border-b border-white/[0.07] px-6 py-5">
              <p className="mono-label">From a real run</p>
              <h3 className="mt-1 text-base font-semibold text-white">Iteration evidence</h3>
            </div>
            {!detail ? (
              <p className="p-6 text-sm leading-6 text-muted">Start the API server to read accepted and reverted patches from persisted iteration logs.</p>
            ) : (
              <div className="divide-y divide-white/[0.06]">
                {detail.iterations.map((iteration) => (
                  <div key={iteration.iteration} className="p-5">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <Badge tone={iteration.score_after > iteration.score_before ? 'success' : 'warning'}>
                        Iteration {iteration.iteration}
                      </Badge>
                      <span className="font-mono text-xs text-muted">
                        {score(iteration.score_before)} <ArrowRight className="inline h-3 w-3" /> {score(iteration.score_after)}
                      </span>
                    </div>
                    <p className="mt-3 text-sm text-slate-200">{iteration.stop_reason || 'No stop reason recorded'}</p>
                    <div className="mt-3 space-y-2">
                      {iteration.changes.map((change, index) => (
                        <p key={`${change.target}-${index}`} className="text-xs leading-5 text-muted">
                          <span className="font-mono text-forge-cyan">{change.kind}</span> · {change.target} · {change.addressed_case_ids.length} case(s)
                        </p>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
