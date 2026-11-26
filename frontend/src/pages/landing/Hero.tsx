import { Link } from 'react-router-dom';
import { ArrowDownRight, ArrowUpRight, Check, ShieldCheck } from 'lucide-react';
import { PipelineCanvas } from '../../components/visuals/PipelineCanvas';
import { buttonClasses } from '../../components/ui';

const signals = [
  'Local Ollama backend',
  'Grounded by retrieved evidence',
  '20+ generated eval cases',
  '≤3 bounded optimization iterations',
];

export function Hero() {
  return (
    <section className="relative overflow-hidden">
      <div className="grid-field pointer-events-none absolute inset-0" aria-hidden />
      <div className="pointer-events-none absolute left-1/2 top-[-260px] h-[520px] w-[900px] -translate-x-1/2 rounded-full bg-forge-blue/[0.09] blur-[110px]" aria-hidden />
      <div className="relative mx-auto grid max-w-7xl items-center gap-14 px-5 pb-20 pt-20 sm:px-8 lg:grid-cols-[1.02fr_1.15fr] lg:gap-10 lg:pb-28 lg:pt-24">
        <div className="rise-in">
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.035] px-3 py-1.5">
            <ShieldCheck className="h-3.5 w-3.5 text-forge-cyan" />
            <span className="mono-label">The agent engineering factory</span>
          </div>
          <h1 className="text-[clamp(2.8rem,6vw,5.2rem)] font-semibold leading-[0.98] tracking-[-0.055em]">
            <span className="text-gradient">Build Agents.</span>
            <br />
            <span className="text-white">Prove They Work.</span>
          </h1>
          <p className="mt-7 max-w-xl text-lg leading-8 text-slate-300">
            ForgeAI turns a brief and a folder of documents into a grounded, evaluated and
            optimized AI agent — with every requirement, score, patch and artifact left open
            for inspection.
          </p>
          <div className="mt-9 flex flex-wrap items-center gap-3">
            <Link to="/app" className={buttonClasses('primary')}>
              Launch Factory <ArrowUpRight className="h-4 w-4" />
            </Link>
            <a href="#pipeline" className={buttonClasses('secondary')}>
              Explore the pipeline <ArrowDownRight className="h-4 w-4" />
            </a>
          </div>
          <ul className="mt-9 grid gap-2.5 sm:grid-cols-2">
            {signals.map((signal) => (
              <li key={signal} className="flex items-center gap-2.5 text-sm text-slate-300">
                <span className="flex h-4 w-4 items-center justify-center rounded-full border border-forge-success/35 bg-forge-success/10">
                  <Check className="h-2.5 w-2.5 text-forge-success" />
                </span>
                {signal}
              </li>
            ))}
          </ul>
        </div>
        <div className="rise-in" style={{ animationDelay: '120ms' }}>
          <PipelineCanvas />
        </div>
      </div>
      <div className="relative border-y border-white/[0.06] bg-ink-900/40">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-5 py-4 sm:px-8">
          <p className="mono-label">One pipeline · eight stages · inspectable output</p>
          <div className="flex flex-wrap gap-2">
            {['PDF', 'DOCX', 'CSV', 'TXT', 'MD'].map((kind) => (
              <span key={kind} className="rounded-md border border-white/10 bg-white/[0.03] px-2 py-1 font-mono text-[10px] text-muted">{kind}</span>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
