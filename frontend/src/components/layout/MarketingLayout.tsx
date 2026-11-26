import { useState } from 'react';
import { Link, Outlet } from 'react-router-dom';
import { ArrowUpRight, Menu, X } from 'lucide-react';
import { Logo } from '../brand/Logo';
import { buttonClasses, StaticNotice } from '../ui';
import { STATIC_MODE, projectMetadataUrl } from '../../lib/api';
import { cx } from '../../lib/format';

const links = [
  { label: 'Product', to: '/#capabilities' },
  { label: 'How it works', to: '/#pipeline' },
  { label: 'Evaluation', to: '/#evaluation' },
  { label: 'Architecture', to: '/#architecture' },
  { label: 'Demos', to: '/#demos' },
];

function NavItems({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <>
      {links.map((link) => {
        const section = link.to.slice(link.to.indexOf('#') + 1);
        return (
          <a
            key={link.label}
            href={`#${section}`}
            onClick={(event) => {
              event.preventDefault();
              document.getElementById(section)?.scrollIntoView({ behavior: 'smooth' });
              onNavigate?.();
            }}
            className="text-sm font-medium text-slate-300 transition-colors hover:text-white"
          >
            {link.label}
          </a>
        );
      })}
    </>
  );
}

export function MarketingLayout() {
  const [open, setOpen] = useState(false);

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 border-b border-white/[0.07] bg-ink-950/80 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-5 sm:px-8">
          <Link to="/" aria-label="ForgeAI home" className="rounded-lg">
            <Logo />
          </Link>
          <nav className="hidden items-center gap-7 lg:flex" aria-label="Primary">
            <NavItems />
          </nav>
          <div className="hidden items-center gap-3 lg:flex">
            <Link to="/app" className={buttonClasses('ghost', 'sm')}>Workspace</Link>
            <Link to="/app" className={buttonClasses('primary', 'sm')}>
              Launch Factory <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <button
            type="button"
            className="rounded-lg p-2 text-slate-300 hover:bg-white/[0.06] lg:hidden"
            aria-label={open ? 'Close navigation' : 'Open navigation'}
            aria-expanded={open}
            onClick={() => setOpen((value) => !value)}
          >
            {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
        <div className={cx('border-t border-white/[0.06] bg-ink-950/95 px-5 py-4 lg:hidden', open ? 'block' : 'hidden')}>
          <nav className="flex flex-col gap-4" aria-label="Mobile">
            <NavItems onNavigate={() => setOpen(false)} />
            <Link to="/app" onClick={() => setOpen(false)} className={buttonClasses('primary', 'sm')}>
              Launch Factory <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </nav>
        </div>
      </header>

      <main>
        {STATIC_MODE ? <div className="mx-auto max-w-7xl px-5 pt-5 sm:px-8"><StaticNotice /></div> : null}
        <Outlet />
      </main>

      <footer className="border-t border-white/[0.07] bg-ink-950/70">
        <div className="mx-auto grid max-w-7xl gap-10 px-5 py-14 sm:px-8 md:grid-cols-[1.4fr_1fr_1fr]">
          <div>
            <Logo />
            <p className="mt-4 max-w-sm text-sm leading-6 text-muted">
              An engineering factory for grounded AI agents. Requirements and documents go in;
              evaluated, critiqued and runnable agents come out.
            </p>
            <p className="mono-label mt-6">Local by design · Ollama only</p>
          </div>
          <div>
            <p className="mono-label mb-4">Product</p>
            <ul className="space-y-2.5 text-sm text-slate-300">
              <li><Link className="hover:text-white" to="/app">Factory workspace</Link></li>
              <li><Link className="hover:text-white" to="/app/playground">Agent playground</Link></li>
              <li><Link className="hover:text-white" to="/app/evaluation">Evaluation</Link></li>
              <li><Link className="hover:text-white" to="/app/artifacts">Artifact explorer</Link></li>
            </ul>
          </div>
          <div>
            <p className="mono-label mb-4">Project</p>
            <ul className="space-y-2.5 text-sm text-slate-300">
              <li><Link className="hover:text-white" to="/app/demos">Demo agents</Link></li>
              <li><Link className="hover:text-white" to="/app/runs">Run history</Link></li>
              <li><Link className="hover:text-white" to="/app/config">Configuration</Link></li>
              <li><a className="hover:text-white" href={projectMetadataUrl}>Project metadata</a></li>
            </ul>
          </div>
        </div>
        <div className="border-t border-white/[0.06] px-5 py-5 text-center text-xs text-muted sm:px-8">
          ForgeAI · Built as a local, artifact-driven engineering system. No fabricated results.
        </div>
      </footer>
    </div>
  );
}
