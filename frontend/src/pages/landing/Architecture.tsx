import { Boxes, Database, Layers, Network, Server, Workflow } from 'lucide-react';
import { SectionHeading, panelClasses } from './shared';

const layers = [
  {
    icon: Layers,
    title: 'Interface',
    items: ['Marketing site', 'Factory workspace', 'Playground', 'Artifact explorer'],
  },
  {
    icon: Boxes,
    title: 'HTTP boundary',
    items: ['FastAPI routes', 'Upload validation', 'Job progress', 'Read-only artifact access'],
  },
  {
    icon: Workflow,
    title: 'Orchestration',
    items: ['FactoryPipeline', 'Progress events', 'Run directories', 'Manifest lifecycle'],
  },
  {
    icon: Network,
    title: 'Engine modules',
    items: ['Intake', 'Ingestion', 'Groundability', 'Generator', 'Eval generator', 'Runner', 'Judge', 'Critic'],
  },
  {
    icon: Database,
    title: 'Persistence',
    items: ['requirements.json', 'generated_evals.json', 'scorecards/', 'iteration_logs/', 'final_report.md'],
  },
  {
    icon: Server,
    title: 'LLM backend',
    items: ['Ollama /api/chat', 'JSON-schema output', 'Local model only', 'No cloud fallback'],
  },
];

export function Architecture() {
  return (
    <section id="architecture" className="mx-auto max-w-7xl scroll-mt-20 px-5 py-24 sm:px-8">
      <SectionHeading
        eyebrow="Architecture"
        title={<>A real system, drawn <span className="text-forge-cyan">as it exists.</span></>}
        description="The frontend and API are new isolated layers. The factory engine remains the single source of truth: these are Python modules in one local process, not independently deployed microservices."
      />
      <div className="mt-12 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
        {layers.map((layer, index) => {
          const Icon = layer.icon;
          return (
            <div key={layer.title} className={`${panelClasses} relative p-5`}>
              <div className="flex items-center justify-between">
                <span className="flex h-9 w-9 items-center justify-center rounded-lg border border-forge-blue/25 bg-forge-blue/[0.08] text-forge-cyan">
                  <Icon className="h-4 w-4" aria-hidden />
                </span>
                <span className="font-mono text-[10px] text-muted">L{index + 1}</span>
              </div>
              <h3 className="mt-4 text-sm font-semibold text-white">{layer.title}</h3>
              <ul className="mt-3 space-y-1.5">
                {layer.items.map((item) => (
                  <li key={item} className="flex items-start gap-2 text-xs leading-5 text-muted">
                    <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-forge-cyan/70" aria-hidden />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>
      <div className="mt-5 flex flex-wrap items-center gap-3 rounded-xl border border-white/[0.08] bg-white/[0.02] px-5 py-4 text-xs text-muted">
        <span className="mono-label">Boundary rule</span>
        <span>The API calls existing engine functions; it never reimplements intake, retrieval, judging or optimization.</span>
      </div>
    </section>
  );
}
