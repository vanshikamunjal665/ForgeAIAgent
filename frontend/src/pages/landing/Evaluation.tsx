import { Link } from 'react-router-dom';
import { CheckCircle2, CircleSlash, ShieldCheck } from 'lucide-react';
import { Badge, SectionHeading, Skeleton, panelClasses } from './shared';
import { useDemoRuns } from '../../hooks/useDemoRuns';
import { percent, score } from '../../lib/format';

type CategoryStat = { category: string; total: number; passed: number; mean: number };

function categoryStats(cases: Array<{ category: string; passed: boolean; final_score: number }>): CategoryStat[] {
  const groups = new Map<string, typeof cases>();
  cases.forEach((item) => groups.set(item.category, [...(groups.get(item.category) ?? []), item]));
  return [...groups.entries()]
    .map(([category, items]) => ({
      category,
      total: items.length,
      passed: items.filter((item) => item.passed).length,
      mean: items.reduce((sum, item) => sum + item.final_score, 0) / items.length,
    }))
    .sort((a, b) => a.category.localeCompare(b.category));
}

export function Evaluation() {
  const { runs, details } = useDemoRuns();
  const detail = Object.values(details)[0];
  const cases = detail?.final?.cases ?? [];
  const stats = categoryStats(cases);

  return (
    <section id="evaluation" className="mx-auto max-w-7xl scroll-mt-20 px-5 py-24 sm:px-8">
      <SectionHeading
        eyebrow="Evaluation first"
        title={<>An agent is only as good as <span className="text-forge-cyan">its evidence.</span></>}
        description="ForgeAI judges refusal boundaries, cited facts, groundedness and output contracts — then keeps deterministic and model scores separate so you can see exactly where a point came from."
      />
      <div className="mt-12 grid gap-5 lg:grid-cols-[1.15fr_0.85fr]">
        <div className={`${panelClasses} overflow-hidden`}>
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.07] px-6 py-5">
            <div>
              <p className="mono-label">Persisted scorecard</p>
              <h3 className="mt-1 text-base font-semibold text-white">
                {detail ? detail.agent?.agent_name ?? detail.run_id : 'Waiting for demo artifact'}
              </h3>
            </div>
            {detail ? <Badge tone="success">Real artifact</Badge> : <Badge tone="neutral">API required</Badge>}
          </div>
          {runs.loading ? (
            <div className="space-y-3 p-6"><Skeleton className="h-20 w-full" /><Skeleton className="h-40 w-full" /></div>
          ) : !detail ? (
            <div className="p-6 text-sm leading-6 text-muted">
              Start the API server to display scores read directly from committed run artifacts.
              ForgeAI will not invent a scorecard for this section.
            </div>
          ) : (
            <div className="p-6">
              <div className="flex flex-wrap items-end gap-8">
                <div>
                  <p className="mono-label">Final score</p>
                  <p className="mt-1 text-5xl font-semibold tracking-tight text-white">{score(detail.final?.overall_score)}</p>
                </div>
                <div>
                  <p className="mono-label">Passed cases</p>
                  <p className="mt-1 text-2xl font-semibold text-forge-success">
                    {detail.final?.passed_cases ?? 0}<span className="text-base text-muted"> / {detail.final?.total_cases ?? 0}</span>
                  </p>
                </div>
                <div>
                  <p className="mono-label">Deterministic</p>
                  <p className="mt-1 text-2xl font-semibold text-white">{score(detail.final?.deterministic_score)}</p>
                </div>
              </div>
              <div className="mt-7 space-y-3">
                {stats.map((stat) => (
                  <div key={stat.category} className="grid grid-cols-[minmax(96px,1fr)_auto] items-center gap-4">
                    <div>
                      <div className="flex justify-between text-xs">
                        <span className="font-mono text-slate-300">{stat.category}</span>
                        <span className="text-muted">{stat.passed}/{stat.total} · mean {score(stat.mean)}</span>
                      </div>
                      <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-white/[0.07]">
                        <div className="h-full rounded-full bg-gradient-to-r from-forge-blue to-forge-cyan" style={{ width: percent(stat.mean) }} />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
              <p className="mt-6 text-xs leading-5 text-muted">
                {detail.final?.validation_note}
              </p>
            </div>
          )}
        </div>
        <div className="space-y-4">
          {[
            { icon: ShieldCheck, title: 'Groundedness', text: 'Citations must resolve to retrieved chunks; claims are checked against the supplied evidence.' },
            { icon: CheckCircle2, title: 'Fact coverage', text: 'Short verbatim spans from source documents must appear in the answer.' },
            { icon: CircleSlash, title: 'Refusal boundaries', text: 'Must-refuse topics are tested explicitly, including domain-specific exclusions.' },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.title} className={`${panelClasses} p-5`}>
                <Icon className="h-5 w-5 text-forge-cyan" aria-hidden />
                <h4 className="mt-3 text-sm font-semibold text-white">{item.title}</h4>
                <p className="mt-1.5 text-xs leading-6 text-muted">{item.text}</p>
              </div>
            );
          })}
        </div>
      </div>
      <div className="mt-6 text-right">
        <Link to="/app/evaluation" className="text-sm font-semibold text-forge-cyan hover:text-white">Open evaluation workspace →</Link>
      </div>
    </section>
  );
}
