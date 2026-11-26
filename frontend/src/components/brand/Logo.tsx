import { cx } from '../../lib/format';

export function LogoMark({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 40 40"
      className={cx('h-9 w-9', className)}
      role="img"
      aria-label="ForgeAI mark"
    >
      <defs>
        <linearGradient id="forge-mark" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#4cc9f0" />
          <stop offset="0.55" stopColor="#5b8cff" />
          <stop offset="1" stopColor="#a78bfa" />
        </linearGradient>
      </defs>
      <path d="M8 8.5 20 4l12 4.5-12 4.6L8 8.5Z" fill="url(#forge-mark)" opacity="0.95" />
      <path d="M8 17.5 20 13l12 4.5-12 4.6L8 17.5Z" fill="url(#forge-mark)" opacity="0.7" />
      <path d="M8 26.5 20 22l12 4.5-12 4.6L8 26.5Z" fill="url(#forge-mark)" opacity="0.45" />
      <circle cx="20" cy="13" r="2.2" fill="#eaf4ff" />
      <path d="M20 13v13.5" stroke="#4cc9f0" strokeWidth="1.2" opacity="0.75" />
    </svg>
  );
}

export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2.5">
      <LogoMark />
      {!compact ? (
        <span className="text-[17px] font-semibold tracking-[-0.03em] text-white">
          Forge<span className="text-forge-cyan">AI</span>
        </span>
      ) : null}
    </span>
  );
}
