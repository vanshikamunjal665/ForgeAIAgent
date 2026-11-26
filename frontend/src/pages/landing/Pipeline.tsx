import { ArrowUpRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import { SectionHeading, panelClasses } from './shared';

const stages = [
  { n: '01', name: 'Intake', text: 'Brief is interviewed into requirements, scope and clarifications.', artifact: 'requirements.json' },
  { n: '02', name: 'Document ingestion', text: 'Supported files are validated, copied and split into traceable chunks.', artifact: 'chunks.json' },
  { n: '03', name: 'Groundability', text: 'Every must-answer topic is checked against retrieved evidence.', artifact: 'groundability.json' },
  { n: '04', name: 'Agent generation', text: 'A declarative definition is generated with retrieval and tool settings.', artifact: 'agent_definition.json' },
  { n: '05', name: 'Evaluation generation', text: 'At least twenty cases are proposed, validated and grounded in source text.', artifact: 'generated_evals.json' },
  { n: '06', name: 'Agent execution', text: 'The generated runtime answers questions using only retrieved evidence and tools.', artifact: 'scorecards/all.json' },
  { n: '07', name: 'Judge', text: 'Deterministic controls and two reversed LLM passes score each case.', artifact: 'initial_scorecard.json' },
  { n: '08', name: 'Critic', text: 'Failures are classified into retrieval, grounding, refusal or prompt defects.', artifact: 'iteration_N.json' },
  { n: '09', name: 'Optimization', text: 'Targeted patches are applied and re-evaluated; regressions are reverted.', artifact: 'iteration_logs/' },
  { n: '10', name: 'Final report', text: 'Scores, limitations, provider stats and artifacts are written for review.', artifact: 'final_report.md' },
];

export function Pipeline() {
  return (
    <section id="pipeline" className="relative scroll-mt-20 border-y border-white/[0.06] bg-ink-900/45">
      <div className="mx-auto max-w-7xl px-5 py-24 sm:px-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <SectionHeading
            eyebrow="How it works"
            title={<>From raw brief to <span className="text-forge-violet">verified agent.</span></>}
            description="Ten real stages. Each one consumes verified inputs and writes an artifact that a reviewer can open."
          />
          <Link to="/app/factory" className="inline-flex items-center gap-1.5 text-sm font-semibold text-forge-cyan hover:text-white">
            Run the factory <ArrowUpRight className="h-4 w-4" />
          </Link>
        </div>
        <div className="mt-12 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {stages.map((stage, index) => (
            <article key={stage.n} className={`${panelClasses} group relative p-5 transition-transform duration-300 hover:-translate-y-1`}>
              <div className="absolute left-5 right-5 top-0 h-px bg-gradient-to-r from-transparent via-forge-blue/45 to-transparent opacity-60" aria-hidden />
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-semibold text-forge-cyan">{stage.n}</span>
                {index < stages.length - 1 ? (
                  <span className="hidden text-[10px] text-muted lg:block">→</span>
                ) : null}
              </div>
              <h3 className="mt-4 text-sm font-semibold text-white">{stage.name}</h3>
              <p className="mt-2 text-xs leading-5 text-muted">{stage.text}</p>
              <p className="mt-4 truncate border-t border-white/[0.06] pt-3 font-mono text-[10px] text-slate-400">{stage.artifact}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
