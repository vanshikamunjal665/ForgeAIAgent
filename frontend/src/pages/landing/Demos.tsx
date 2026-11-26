import { Link } from 'react-router-dom';
import { ArrowUpRight, Boxes, FileText, TableProperties } from 'lucide-react';
import { Badge, EmptyState, SectionHeading, Skeleton, StatusPill, panelClasses } from './shared';
import { useDemoRuns } from '../../hooks/useDemoRuns';
import { score } from '../../lib/format';
import type { RunDetail } from '../../types';

const demoMeta = [
  {
    key: 'hr_policy',
    name: 'HR Policy Assistant',
    description: 'Answers shore-staff policy questions from a handbook, leave policy and code of conduct.',
    icon: FileText,
  },
  {
    key: 'ship_spares',
    name: 'Ship Spares Assistant',
    description: 'Handles catalogue, supplier-term and procurement questions with a CSV-backed tool.',
    icon: TableProperties,
  },
];

function findDemo(details: Record<string, RunDetail>, key: string): RunDetail | undefined {
  return Object.values(details).find((detail) => detail.run_dir.replace(/\\/g, '/').includes(`/demos/${key}/`));
}

export function Demos() {
  const { runs, details } = useDemoRuns();

  return (
    <section id="demos" className="mx-auto max-w-7xl scroll-mt-20 px-5 py-24 sm:px-8">
      <SectionHeading
        eyebrow="Demo agents"
        title={<>Two complete runs. <span className="text-forge-cyan">Real artifacts.</span></>}
        description="Each showcase below reads its status and score from a persisted run artifact. If the API is unavailable, the section says so instead of inventing results."
      />
      {runs.loading ? (
        <div className="mt-12 grid gap-5 md:grid-cols-2"><Skeleton className="h-64" /><Skeleton className="h-64" /></div>
      ) : !Object.keys(details).length ? (
        <div className="mt-12">
          <EmptyState
            icon={<Boxes className="h-5 w-5" />}
            title="Demo artifacts are not available yet"
            description="Start the API server with the repository root as the working directory, then reload this page."
          />
        </div>
      ) : (
        <div className="mt-12 grid gap-5 md:grid-cols-2">
          {demoMeta.map((meta) => {
            const detail = findDemo(details, meta.key);
            const Icon = meta.icon;
            if (!detail) {
              return (
                <div key={meta.key} className={`${panelClasses} p-6`}>
                  <h3 className="text-lg font-semibold text-white">{meta.name}</h3>
                  <p className="mt-2 text-sm text-muted">{meta.description}</p>
                  <p className="mt-5 text-xs text-forge-warning">Artifact unavailable for this demo.</p>
                </div>
              );
            }
            const tools = Object.keys(detail.tools?.selected ?? {});
            return (
              <article key={meta.key} className={`${panelClasses} group relative overflow-hidden p-6`}>
                <div className="pointer-events-none absolute -right-16 -top-16 h-40 w-40 rounded-full bg-forge-blue/[0.08] blur-3xl" aria-hidden />
                <div className="flex items-start justify-between gap-4">
                  <span className="flex h-11 w-11 items-center justify-center rounded-xl border border-forge-blue/25 bg-forge-blue/[0.08] text-forge-cyan">
                    <Icon className="h-5 w-5" aria-hidden />
                  </span>
                  <StatusPill status={detail.status} />
                </div>
                <h3 className="mt-5 text-xl font-semibold tracking-tight text-white">{detail.agent?.agent_name ?? meta.name}</h3>
                <p className="mt-2 text-sm leading-6 text-muted">{meta.description}</p>
                <dl className="mt-6 grid grid-cols-2 gap-4 border-t border-white/[0.07] pt-5 text-sm">
                  <div>
                    <dt className="mono-label">Final score</dt>
                    <dd className="mt-1 text-2xl font-semibold text-white">{score(detail.final?.overall_score)}</dd>
                  </div>
                  <div>
                    <dt className="mono-label">Cases</dt>
                    <dd className="mt-1 text-2xl font-semibold text-white">{detail.final?.passed_cases ?? 0}<span className="text-sm text-muted">/{detail.final?.total_cases ?? 0}</span></dd>
                  </div>
                </dl>
                <div className="mt-4 flex flex-wrap items-center gap-2">
                  <Badge tone="neutral">Model {detail.model}</Badge>
                  <Badge tone="neutral">Tools {tools.length ? tools.join(', ') : 'none'}</Badge>
                </div>
                <p className="mt-3 truncate font-mono text-[10px] text-muted">Run {detail.run_id}</p>
                <Link
                  to={`/app/demos?run=${encodeURIComponent(detail.run_id)}`}
                  className="mt-5 inline-flex items-center gap-1.5 text-sm font-semibold text-forge-cyan hover:text-white"
                >
                  Inspect guided demo <ArrowUpRight className="h-4 w-4" />
                </Link>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
