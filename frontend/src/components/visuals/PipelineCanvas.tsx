const stages = [
  { x: 34, label: '01', name: 'Brief', sub: 'Intake' },
  { x: 184, label: '02', name: 'Docs', sub: 'Ingest' },
  { x: 334, label: '03', name: 'Forge', sub: 'Generate' },
  { x: 484, label: '04', name: 'Evaluate', sub: 'Judge' },
  { x: 634, label: '05', name: 'Critic', sub: 'Optimize' },
  { x: 784, label: '06', name: 'Agent', sub: 'Runnable' },
];

export function PipelineCanvas() {
  return (
    <div className="panel relative overflow-hidden p-4 sm:p-5">
      <div className="grid-field pointer-events-none absolute inset-0" aria-hidden />
      <div className="pointer-events-none absolute -left-16 top-10 h-52 w-52 rounded-full bg-forge-blue/15 blur-3xl" aria-hidden />
      <div className="pointer-events-none absolute -right-10 bottom-0 h-52 w-52 rounded-full bg-forge-violet/10 blur-3xl" aria-hidden />
      <svg
        viewBox="0 0 930 320"
        className="relative w-full"
        role="img"
        aria-label="ForgeAI pipeline: brief, documents, generation, evaluation, critique and runnable agent"
      >
        <defs>
          <linearGradient id="flow" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0" stopColor="#4cc9f0" stopOpacity="0.2" />
            <stop offset="0.5" stopColor="#5b8cff" />
            <stop offset="1" stopColor="#a78bfa" stopOpacity="0.75" />
          </linearGradient>
          <linearGradient id="nodeFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#16233d" />
            <stop offset="1" stopColor="#0b1324" />
          </linearGradient>
        </defs>

        <path
          d="M96 164 C140 118 148 118 188 164 C228 210 236 210 276 164 C316 118 324 118 364 164 C404 210 412 210 452 164 C492 118 500 118 540 164 C580 210 588 210 628 164 C668 118 676 118 716 164 C756 210 764 210 804 164"
          fill="none"
          stroke="url(#flow)"
          strokeWidth="2"
          opacity="0.35"
        />
        <path
          d="M96 164 C140 118 148 118 188 164 C228 210 236 210 276 164 C316 118 324 118 364 164 C404 210 412 210 452 164 C492 118 500 118 540 164 C580 210 588 210 628 164 C668 118 676 118 716 164 C756 210 764 210 804 164"
          fill="none"
          stroke="url(#flow)"
          strokeWidth="2"
          strokeDasharray="5 9"
          className="animate-flow"
        />

        {stages.map((stage, index) => (
          <g key={stage.name}>
            <rect
              x={stage.x}
              y={132}
              width={112}
              height={64}
              rx="12"
              fill="url(#nodeFill)"
              stroke={index === 2 ? '#4cc9f0' : 'rgba(150,180,225,0.22)'}
              strokeWidth={index === 2 ? 1.5 : 1}
            />
            <circle cx={stage.x + 18} cy={152} r="9" fill={index === 2 ? '#4cc9f0' : '#5b8cff'} opacity={index === 2 ? 0.95 : 0.45} />
            <text x={stage.x + 18} y={155} textAnchor="middle" fontSize="8" fontWeight="700" fill="#06101f">{stage.label}</text>
            <text x={stage.x + 34} y={156} fontSize="12" fontWeight="600" fill="#eaf1ff">{stage.name}</text>
            <text x={stage.x + 18} y={181} fontSize="10" fill="#8ba0bd" fontFamily="var(--font-mono)">{stage.sub}</text>
          </g>
        ))}

        <g>
          <rect x="252" y="42" width="150" height="46" rx="10" fill="#101a2e" stroke="rgba(150,180,225,0.16)" />
          <text x="267" y="61" fontSize="9" fill="#8ba0bd" fontFamily="var(--font-mono)">REQUIREMENTS</text>
          <text x="267" y="77" fontSize="11" fill="#dbe7f8">scope · refusal boundaries</text>
        </g>
        <g>
          <rect x="498" y="238" width="176" height="46" rx="10" fill="#101a2e" stroke="rgba(150,180,225,0.16)" />
          <text x="513" y="257" fontSize="9" fill="#8ba0bd" fontFamily="var(--font-mono)">SCORECARD</text>
          <text x="513" y="273" fontSize="11" fill="#dbe7f8">grounded · refusal · facts</text>
        </g>
        <g>
          <rect x="690" y="42" width="176" height="46" rx="10" fill="#101a2e" stroke="rgba(150,180,225,0.16)" />
          <text x="705" y="61" fontSize="9" fill="#8ba0bd" fontFamily="var(--font-mono)">ITERATION LOG</text>
          <text x="705" y="77" fontSize="11" fill="#dbe7f8">classify · patch · verify</text>
        </g>

        <circle cx="96" cy="164" r="3.5" fill="#4cc9f0" className="animate-pulse-soft" />
        <circle cx="804" cy="164" r="3.5" fill="#a78bfa" className="animate-pulse-soft" />
      </svg>
      <div className="relative mt-2 flex flex-wrap items-center justify-between gap-3 border-t border-white/[0.06] pt-4">
        <p className="text-xs text-muted">Every stage writes inspected artifacts. Nothing is silently replaced.</p>
        <p className="mono-label">Local engine · real pipeline</p>
      </div>
    </div>
  );
}
