import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { AlertTriangle, Inbox, LoaderCircle, RefreshCw } from 'lucide-react';
import { cx, statusTone } from '../lib/format';

export const panelClasses = 'panel p-5 sm:p-6';

export function buttonClasses(
  variant: 'primary' | 'secondary' | 'ghost' | 'danger' = 'secondary',
  size: 'sm' | 'md' = 'md',
): string {
  const base = 'inline-flex items-center justify-center gap-2 rounded-lg font-semibold transition-all duration-200 disabled:cursor-not-allowed disabled:opacity-45';
  const sizing = size === 'sm' ? 'px-3 py-1.5 text-xs' : 'px-4 py-2.5 text-sm';
  const variants = {
    primary:
      'bg-gradient-to-r from-forge-blue to-forge-cyan text-[#04111f] shadow-[0_10px_30px_-14px_rgba(76,201,240,0.9)] hover:brightness-110',
    secondary:
      'border border-white/12 bg-white/[0.045] text-slate-100 hover:border-white/25 hover:bg-white/[0.08]',
    ghost: 'text-slate-300 hover:bg-white/[0.06] hover:text-white',
    danger: 'border border-forge-danger/35 bg-forge-danger/10 text-red-200 hover:bg-forge-danger/20',
  };
  return cx(base, sizing, variants[variant]);
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
  size?: 'sm' | 'md';
  loading?: boolean;
};

export function Button({ variant = 'secondary', size = 'md', loading, className, children, disabled, ...rest }: ButtonProps) {
  return (
    <button
      className={cx(buttonClasses(variant, size), className)}
      disabled={disabled || loading}
      {...rest}
    >
      {loading ? <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden /> : null}
      {children}
    </button>
  );
}

export function Badge({
  children,
  tone = 'info',
  className,
}: {
  children: ReactNode;
  tone?: 'info' | 'success' | 'warning' | 'danger' | 'neutral';
  className?: string;
}) {
  const tones = {
    info: 'border-forge-blue/30 bg-forge-blue/10 text-blue-200',
    success: 'border-forge-success/30 bg-forge-success/10 text-emerald-200',
    warning: 'border-forge-warning/30 bg-forge-warning/10 text-amber-200',
    danger: 'border-forge-danger/30 bg-forge-danger/10 text-red-200',
    neutral: 'border-white/12 bg-white/[0.04] text-slate-300',
  };
  return (
    <span
      className={cx(
        'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold tracking-wide',
        tones[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

export function StatusPill({ status }: { status: string }) {
  return (
    <Badge tone={statusTone(status)}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" aria-hidden />
      {status || 'UNKNOWN'}
    </Badge>
  );
}

export function Panel({ children, className, ...rest }: { children: ReactNode; className?: string } & React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={cx('panel p-5 sm:p-6', className)} {...rest}>
      {children}
    </div>
  );
}

export function SectionHeading({
  eyebrow,
  title,
  description,
  align = 'left',
}: {
  eyebrow: string;
  title: ReactNode;
  description?: ReactNode;
  align?: 'left' | 'center';
}) {
  return (
    <div className={cx('max-w-3xl', align === 'center' && 'mx-auto text-center')}>
      <p className="mono-label mb-3">{eyebrow}</p>
      <h2 className="text-3xl font-semibold tracking-[-0.035em] text-white sm:text-4xl">{title}</h2>
      {description ? <p className="mt-4 text-base leading-7 text-muted">{description}</p> : null}
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cx('animate-pulse rounded-lg bg-white/[0.055]', className)} aria-hidden />;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-white/12 bg-white/[0.015] px-6 py-14 text-center">
      <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl border border-white/12 bg-white/[0.04] text-muted">
        {icon ?? <Inbox className="h-5 w-5" />}
      </div>
      <h3 className="text-sm font-semibold text-slate-100">{title}</h3>
      <p className="mt-2 max-w-md text-sm leading-6 text-muted">{description}</p>
      {action ? <div className="mt-5">{action}</div> : null}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-forge-danger/25 bg-forge-danger/[0.07] p-4 text-sm text-red-100">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-forge-danger" aria-hidden />
      <div className="flex-1">
        <p className="font-semibold">Something went wrong</p>
        <p className="mt-1 leading-6 text-red-200/80">{message}</p>
      </div>
      {onRetry ? (
        <Button size="sm" variant="ghost" onClick={onRetry}>
          <RefreshCw className="h-3.5 w-3.5" /> Retry
        </Button>
      ) : null}
    </div>
  );
}

export function Stat({
  label,
  value,
  hint,
  tone = 'default',
}: {
  label: string;
  value: ReactNode;
  hint?: string;
  tone?: 'default' | 'accent' | 'success';
}) {
  const valueTone = tone === 'accent' ? 'text-forge-cyan' : tone === 'success' ? 'text-forge-success' : 'text-white';
  return (
    <div className="rounded-xl border border-white/10 bg-white/[0.025] p-4">
      <p className="mono-label">{label}</p>
      <p className={cx('mt-2 text-2xl font-semibold tracking-tight', valueTone)}>{value}</p>
      {hint ? <p className="mt-1 text-xs text-muted">{hint}</p> : null}
    </div>
  );
}

export function KeyValue({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-1 border-b border-white/[0.06] py-2.5 last:border-0 sm:flex-row sm:gap-6">
      <dt className="w-40 shrink-0 text-xs font-medium text-muted">{label}</dt>
      <dd className="min-w-0 flex-1 text-sm text-slate-200">{children}</dd>
    </div>
  );
}

export function Meter({ value, label }: { value: number; label?: string }) {
  return (
    <div>
      {label ? <div className="mb-1.5 flex justify-between text-xs text-muted"><span>{label}</span><span>{value.toFixed(0)}%</span></div> : null}
      <div className="h-1.5 overflow-hidden rounded-full bg-white/[0.07]">
        <div
          className="h-full rounded-full bg-gradient-to-r from-forge-blue to-forge-cyan transition-[width] duration-500"
          style={{ width: `${Math.max(0, Math.min(100, value * 100))}%` }}
        />
      </div>
    </div>
  );
}

export function StaticNotice() {
  return (
    <div
      role="note"
      className="flex items-start gap-3 rounded-xl border border-forge-warning/25 bg-forge-warning/[0.07] px-4 py-3 text-xs leading-6 text-amber-100"
    >
      <AlertTriangle className="mt-1 h-4 w-4 shrink-0 text-forge-warning" aria-hidden />
      <p>
        <strong className="font-semibold text-white">Static Space demo.</strong> Factory and chat actions are disabled
        because this host does not run Ollama. The pages below show real committed artifacts from the two demo runs.
        Run the FastAPI + Ollama stack locally to enable live actions.
      </p>
    </div>
  );
}
