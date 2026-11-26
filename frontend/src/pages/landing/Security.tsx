import { Check, LockKeyhole } from 'lucide-react';
import { SectionHeading, panelClasses } from './shared';

const principles = [
  {
    title: 'Grounded by construction',
    text: 'Answers are generated from retrieved chunks; citations must resolve to evidence actually supplied to the agent.',
  },
  {
    title: 'Controlled tools',
    text: 'A small registry is attached only on explicit brief signals. Tool arguments are validated and paths are never model-supplied.',
  },
  {
    title: 'Unsupported topics are explicit',
    text: 'The guard converts unsupported brief topics into refusal boundaries and records them; nothing is silently dropped.',
  },
  {
    title: 'Budgets are enforced',
    text: 'Intake asks at most five questions, evaluation generates at least twenty cases, and optimization is capped at three iterations.',
  },
  {
    title: 'Artifact-based reporting',
    text: 'Manifests, scorecards, logs and reports are persisted for inspection; failures and deterministic fallbacks are disclosed.',
  },
  {
    title: 'Local-only backend',
    text: 'Ollama is the only supported model backend. No API keys, no cloud fallback, and no secret values exposed by the frontend.',
  },
];

export function Security() {
  return (
    <section className="border-y border-white/[0.06] bg-ink-900/40">
      <div className="mx-auto max-w-7xl px-5 py-24 sm:px-8">
        <SectionHeading
          eyebrow="Engineering principles"
          title={<>Trust is something you <span className="text-forge-success">can inspect.</span></>}
          description="These are implementation facts, not certifications. ForgeAI keeps the controls visible in its artifacts and its UI."
        />
        <div className="mt-12 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {principles.map((principle) => (
            <div key={principle.title} className={`${panelClasses} p-5`}>
              <LockKeyhole className="h-5 w-5 text-forge-success" aria-hidden />
              <h3 className="mt-4 flex items-center gap-2 text-sm font-semibold text-white">
                <Check className="h-3.5 w-3.5 text-forge-success" aria-hidden />
                {principle.title}
              </h3>
              <p className="mt-2 text-xs leading-6 text-muted">{principle.text}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
