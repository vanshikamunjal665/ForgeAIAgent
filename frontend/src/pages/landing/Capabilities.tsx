import {
  Bot,
  FileBarChart2,
  Gavel,
  GitBranch,
  ListChecks,
  ScanSearch,
  TerminalSquare,
  Workflow,
} from 'lucide-react';
import { SectionHeading, panelClasses } from './shared';
import { cx } from '../../lib/format';

const capabilities = [
  {
    icon: ListChecks,
    title: 'Intelligent Intake',
    text: 'Extracts requirements from a brief, defines must-answer topics and refusal boundaries, and asks at most five clarifying questions.',
    tag: '01 / intake',
    span: 'lg:col-span-2',
  },
  {
    icon: ScanSearch,
    title: 'Groundability Guard',
    text: 'Checks requested coverage against retrieved source evidence before an agent is generated.',
    tag: '02 / guard',
    span: '',
  },
  {
    icon: Bot,
    title: 'Agent Generation',
    text: 'Produces a declarative definition: system instructions, retrieval settings, output contract and only the tools the brief justifies.',
    tag: '03 / blueprint',
    span: 'lg:col-span-2',
  },
  {
    icon: GitBranch,
    title: 'Automated Evaluation',
    text: 'Generates at least twenty validated cases across answerable, refusal, ambiguous and cross-document categories.',
    tag: '04 / evals',
    span: '',
  },
  {
    icon: Gavel,
    title: 'Bias-Aware Judge',
    text: 'Combines deterministic checks with two reversed-order local LLM judging passes, kept separate in every scorecard.',
    tag: '05 / judge',
    span: '',
  },
  {
    icon: Workflow,
    title: 'Critic–Optimizer',
    text: 'Classifies failures, applies targeted patches, re-evaluates and reverts regressions within a three-iteration budget.',
    tag: '06 / optimise',
    span: 'lg:col-span-2',
  },
  {
    icon: TerminalSquare,
    title: 'Agent Playground',
    text: 'Runs the generated agent against your questions and shows real citations, refusal state and tool activity.',
    tag: '07 / runtime',
    span: '',
  },
  {
    icon: FileBarChart2,
    title: 'Artifacts & Reporting',
    text: 'Every run persists requirements, evidence, evals, scorecards, iteration logs, reports and provider statistics.',
    tag: '08 / evidence',
    span: 'lg:col-span-2',
  },
];

export function Capabilities() {
  return (
    <section id="capabilities" className="mx-auto max-w-7xl scroll-mt-20 px-5 py-24 sm:px-8">
      <SectionHeading
        eyebrow="The platform"
        title={<>Engineering discipline, <span className="text-forge-cyan">built into the loop.</span></>}
        description="ForgeAI is not a prompt box. Each stage has a defined contract, writes an artifact, and hands verified context to the next stage."
      />
      <div className="mt-12 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {capabilities.map((capability) => {
          const Icon = capability.icon;
          return (
            <article
              key={capability.title}
              className={cx(panelClasses, 'group relative overflow-hidden p-6 transition-colors duration-300 hover:border-forge-blue/35', capability.span)}
            >
              <div className="pointer-events-none absolute -right-12 -top-12 h-32 w-32 rounded-full bg-forge-blue/[0.07] opacity-0 blur-2xl transition-opacity duration-300 group-hover:opacity-100" aria-hidden />
              <div className="relative flex items-start justify-between gap-4">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-forge-blue/25 bg-forge-blue/[0.09] text-forge-cyan">
                  <Icon className="h-5 w-5" aria-hidden />
                </span>
                <span className="mono-label">{capability.tag}</span>
              </div>
              <h3 className="relative mt-6 text-lg font-semibold tracking-tight text-white">{capability.title}</h3>
              <p className="relative mt-2.5 max-w-xl text-sm leading-6 text-muted">{capability.text}</p>
            </article>
          );
        })}
      </div>
    </section>
  );
}
