import { Boxes, Cpu, LockKeyhole, Settings2, Wrench } from 'lucide-react';
import { Badge, ErrorState, Panel, Skeleton, StatusPill } from '../../components/ui';
import { useAsync } from '../../hooks/useAsync';
import { api, projectMetadataUrl } from '../../lib/api';
import { score } from '../../lib/format';

const groups = [
  {
    title: 'Model backend',
    icon: Cpu,
    keys: ['backend', 'model', 'base_url', 'local_only'],
  },
  {
    title: 'Factory budgets',
    icon: Settings2,
    keys: ['max_iterations', 'min_evals', 'target_score', 'max_questions'],
  },
  {
    title: 'Retrieval & generation',
    icon: Boxes,
    keys: ['chunk_chars', 'chunk_overlap', 'top_k', 'retrieval_threshold', 'judge_weight'],
  },
] as const;

const labels: Record<string, string> = {
  backend: 'Backend',
  model: 'Model',
  base_url: 'Base URL',
  local_only: 'Local only',
  max_iterations: 'Max iterations',
  min_evals: 'Minimum evals',
  target_score: 'Target score',
  max_questions: 'Clarifying questions',
  chunk_chars: 'Chunk size',
  chunk_overlap: 'Chunk overlap',
  top_k: 'Top-K retrieval',
  retrieval_threshold: 'Retrieval threshold',
  judge_weight: 'Judge weight',
};

export function ConfigPage() {
  const config = useAsync(() => api.config(), []);
  const health = useAsync(() => api.health(), []);
  const project = useAsync(() => api.project(), []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="mono-label">Configuration</p>
          <h2 className="mt-1 text-2xl font-semibold tracking-tight text-white">Engine settings</h2>
          <p className="mt-1 text-sm text-muted">Read directly from the active environment. The UI does not fake editable settings.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Badge tone="neutral">Version {project.data?.version ?? '—'}</Badge>
          {health.data?.available ? <StatusPill status="SUPPORTED" /> : <StatusPill status="FAILED" />}
        </div>
      </div>

      {config.loading || health.loading ? (
        <Panel><Skeleton className="h-72 w-full" /></Panel>
      ) : config.error ? (
        <ErrorState message={config.error} onRetry={config.reload} />
      ) : !config.data ? (
        <Panel><p className="text-sm text-muted">Configuration is unavailable.</p></Panel>
      ) : (
        <>
          <div className="grid gap-4 lg:grid-cols-3">
            {groups.map((group) => {
              const Icon = group.icon;
              return (
                <Panel key={group.title}>
                  <div className="flex items-center gap-2">
                    <Icon className="h-4 w-4 text-forge-cyan" />
                    <h3 className="text-sm font-semibold text-white">{group.title}</h3>
                  </div>
                  <dl className="mt-4 space-y-3">
                    {group.keys.map((key) => {
                      const value = key === 'local_only'
                        ? project.data?.local_only
                        : (config.data as unknown as Record<string, unknown>)[key];
                      const display = key === 'target_score' || key === 'retrieval_threshold' || key === 'judge_weight'
                        ? score(typeof value === 'number' ? value : null)
                        : value === undefined || value === null || value === ''
                          ? '—'
                          : String(value);
                      return (
                        <div key={key} className="flex flex-wrap justify-between gap-3 border-b border-white/[0.05] pb-2.5 last:border-0 last:pb-0">
                          <dt className="text-xs text-muted">{labels[key] ?? key}</dt>
                          <dd className="max-w-[62%] break-all font-mono text-[11px] text-slate-200">{display}</dd>
                        </div>
                      );
                    })}
                  </dl>
                </Panel>
              );
            })}
          </div>

          <Panel>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <Wrench className="h-4 w-4 text-forge-violet" />
                <div>
                  <h3 className="text-sm font-semibold text-white">Tool registry</h3>
                  <p className="mt-0.5 text-xs text-muted">Tools attach only when the brief signals a real need.</p>
                </div>
              </div>
              <Badge tone="neutral">{config.data.tools.length} registered</Badge>
            </div>
            <div className="mt-5 overflow-x-auto">
              <table className="w-full min-w-[680px] text-left text-xs">
                <thead>
                  <tr className="border-b border-white/[0.08] text-muted">
                    <th className="pb-3 font-medium">Tool</th>
                    <th className="pb-3 font-medium">Description</th>
                    <th className="pb-3 font-medium">Attach when</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[0.05]">
                  {config.data.tools.map((tool) => (
                    <tr key={tool.name}>
                      <td className="py-3 font-mono text-forge-cyan">{tool.name}</td>
                      <td className="py-3 pr-6 leading-5 text-slate-300">{tool.description}</td>
                      <td className="py-3 leading-5 text-muted">{tool.when_to_use}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <details className="mt-4 rounded-lg border border-white/[0.07] bg-ink-950/40 p-4">
              <summary className="cursor-pointer text-xs font-semibold text-white">Parameters</summary>
              <div className="mt-3 grid gap-3 md:grid-cols-2">
                {config.data.tools.map((tool) => (
                  <div key={tool.name}>
                    <p className="font-mono text-[11px] text-forge-cyan">{tool.name}</p>
                    <p className="mt-1 text-[11px] leading-5 text-muted">
                      {Object.entries(tool.parameters ?? {}).map(([name, description]) => `${name}: ${description}`).join(' · ') || 'No parameters'}
                    </p>
                  </div>
                ))}
              </div>
            </details>
          </Panel>

          <div className="grid gap-4 lg:grid-cols-2">
            <Panel>
              <div className="flex items-center gap-2">
                <LockKeyhole className="h-4 w-4 text-forge-success" />
                <h3 className="text-sm font-semibold text-white">Runtime model</h3>
              </div>
              <dl className="mt-4 space-y-2 text-xs">
                <div className="flex justify-between gap-4"><dt className="text-muted">Available</dt><dd className={health.data?.available ? 'text-forge-success' : 'text-forge-danger'}>{String(health.data?.available ?? false)}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Configured model</dt><dd className="font-mono text-slate-200">{health.data?.model ?? '—'}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Connection detail</dt><dd className="max-w-[62%] text-right text-slate-300">{health.data?.detail ?? '—'}</dd></div>
              </dl>
              {health.data?.models?.length ? (
                <div className="mt-4">
                  <p className="mono-label">Local models seen by Ollama</p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {health.data.models.map((model) => <span key={model} className="rounded-md border border-white/[0.08] bg-white/[0.02] px-2 py-1 font-mono text-[10px] text-slate-300">{model}</span>)}
                  </div>
                </div>
              ) : null}
            </Panel>

            <Panel>
              <div className="flex items-center gap-2">
                <Settings2 className="h-4 w-4 text-forge-blue" />
                <h3 className="text-sm font-semibold text-white">Change control</h3>
              </div>
              <p className="mt-3 text-xs leading-6 text-muted">
                Settings are loaded from <span className="font-mono text-slate-300">{config.data.config_source}</span>.
                Values are read-only here because the engine and its artifacts must remain the source of truth.
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                <Badge tone="warning">Read-only in UI</Badge>
                <Badge tone={config.data.mutable_at_runtime ? 'warning' : 'success'}>
                  {config.data.mutable_at_runtime ? 'Mutable at runtime' : 'Immutable at runtime'}
                </Badge>
                <Badge tone="neutral">Local-only backend</Badge>
              </div>
              {project.data?.readme_available ? (
                <p className="mt-4 text-xs text-muted">Project metadata is available at <a className="text-forge-cyan hover:text-white" href={projectMetadataUrl}>{projectMetadataUrl}</a>.</p>
              ) : null}
            </Panel>
          </div>
        </>
      )}
    </div>
  );
}
