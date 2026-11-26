import { Link } from 'react-router-dom';
import { ArrowUpRight, Sparkles } from 'lucide-react';
import { buttonClasses } from '../../components/ui';

export function ClosingCta() {
  return (
    <section className="relative overflow-hidden border-t border-white/[0.06]">
      <div className="grid-field pointer-events-none absolute inset-0" aria-hidden />
      <div className="pointer-events-none absolute left-1/2 top-1/2 h-72 w-[720px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-forge-blue/[0.1] blur-[100px]" aria-hidden />
      <div className="relative mx-auto max-w-4xl px-5 py-24 text-center sm:px-8">
        <Sparkles className="mx-auto h-6 w-6 text-forge-cyan" aria-hidden />
        <h2 className="mt-6 text-4xl font-semibold tracking-[-0.045em] text-white sm:text-5xl">
          From a brief to a <span className="text-gradient">tested agent.</span>
        </h2>
        <p className="mx-auto mt-5 max-w-2xl text-base leading-7 text-slate-300">
          Open the workspace to run the factory, inspect a real scorecard, or ask a generated agent
          a question and see the evidence behind its answer.
        </p>
        <div className="mt-9 flex flex-wrap justify-center gap-3">
          <Link to="/app" className={buttonClasses('primary')}>
            Launch ForgeAI Factory <ArrowUpRight className="h-4 w-4" />
          </Link>
          <Link to="/app/demos" className={buttonClasses('secondary')}>Explore the demos</Link>
        </div>
      </div>
    </section>
  );
}
