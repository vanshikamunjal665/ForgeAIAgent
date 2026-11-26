import { useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Check, Copy, ExternalLink, FileCode2, Search } from 'lucide-react';
import { Badge, Button, EmptyState, ErrorState, Panel, Skeleton, StatusPill } from '../../components/ui';
import { RunPicker } from '../../components/RunPicker';
import { useAsync } from '../../hooks/useAsync';
import { STATIC_MODE, api, artifactDataUrl } from '../../lib/api';
import { bytes, cx } from '../../lib/format';
import type { ArtifactItem } from '../../types';

function groupArtifacts(items: ArtifactItem[]) {
  const groups = new Map<string, ArtifactItem[]>();
  items.forEach((item) => {
    const parts = item.path.split('/');
    const folder = parts.length > 1 ? parts.slice(0, -1).join('/') : 'root';
    groups.set(folder, [...(groups.get(folder) ?? []), item]);
  });
  return [...groups.entries()].sort(([a], [b]) => a.localeCompare(b));
}

export function ArtifactsPage() {
  const [params, setParams] = useSearchParams();
  const runId = params.get('run') ?? '';
  const initialArtifact = params.get('artifact') ?? '';
  const [selected, setSelected] = useState(initialArtifact);
  const [query, setQuery] = useState('');
  const [copied, setCopied] = useState(false);
  const artifacts = useAsync(() => (runId ? api.artifacts(runId) : Promise.resolve([] as ArtifactItem[])), [runId]);
  const content = useAsync(
    () => (runId && selected ? api.artifact(runId, selected) : Promise.resolve(null)),
    [runId, selected],
  );

  const visible = (artifacts.data ?? []).filter((item) =>
    !query || item.path.toLowerCase().includes(query.toLowerCase()),
  );
  const groups = useMemo(() => groupArtifacts(visible), [visible]);

  const selectRun = (next: string) => {
    setSelected('');
    setCopied(false);
    const nextParams = new URLSearchParams(params);
    if (next) nextParams.set('run', next);
    else nextParams.delete('run');
    nextParams.delete('artifact');
    setParams(nextParams, { replace: true });
  };

  const selectArtifact = (path: string) => {
    setSelected(path);
    setCopied(false);
    const nextParams = new URLSearchParams(params);
    nextParams.set('artifact', path);
    setParams(nextParams, { replace: true });
  };

  const copyPath = async () => {
    if (!selected) return;
    try {
      await navigator.clipboard.writeText(selected);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="mono-label">Artifact explorer</p>
          <h2 className="mt-1 text-2xl font-semibold tracking-tight text-white">Inspect the run directory</h2>
          <p className="mt-1 text-sm text-muted">Files are read directly from the persisted run. Hidden files and non-text formats are excluded.</p>
        </div>
        <RunPicker value={runId} onChange={selectRun} label="Run directory" />
      </div>

      {!runId ? (
        <EmptyState
          icon={<FileCode2 className="h-5 w-5" />}
          title="Choose a run directory"
          description="Select a run to browse its requirements, scorecards, logs, reports and source copies."
          action={<Link to="/app/runs" className="text-sm font-semibold text-forge-cyan hover:text-white">Browse runs →</Link>}
        />
      ) : artifacts.loading ? (
        <Panel><Skeleton className="h-72 w-full" /></Panel>
      ) : artifacts.error ? (
        <ErrorState message={artifacts.error} onRetry={artifacts.reload} />
      ) : !artifacts.data?.length ? (
        <EmptyState title="No readable artifacts" description="This run directory contains no previewable text or JSON files." />
      ) : (
        <div className="grid gap-5 xl:grid-cols-[0.72fr_1.28fr]">
          <Panel className="p-0">
            <div className="border-b border-white/[0.07] p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="mono-label">{artifacts.data.length} files</p>
                <Badge tone="neutral">{groups.length} folders</Badge>
              </div>
              <label className="relative mt-3 block">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
                <input className="control pl-9" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Filter paths" aria-label="Filter artifacts" />
              </label>
            </div>
            <div className="max-h-[760px] overflow-y-auto p-3">
              {!groups.length ? <p className="p-4 text-sm text-muted">No artifact paths match that filter.</p> : groups.map(([folder, items]) => (
                <div key={folder} className="mb-4">
                  <p className="mono-label mb-1.5 px-2">{folder}/</p>
                  <ul className="space-y-1">
                    {items.map((item) => (
                      <li key={item.path}>
                        <button
                          type="button"
                          onClick={() => selectArtifact(item.path)}
                          className={cx(
                            'flex w-full items-center gap-2 rounded-lg px-2 py-2 text-left transition-colors hover:bg-white/[0.05]',
                            selected === item.path && 'bg-forge-blue/[0.12]',
                          )}
                        >
                          <FileCode2 className="h-3.5 w-3.5 shrink-0 text-muted" />
                          <span className="min-w-0 flex-1 truncate font-mono text-[11px] text-slate-300">{item.name}</span>
                          <span className="font-mono text-[10px] text-muted">{bytes(item.size)}</span>
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </Panel>

          <Panel className="p-0">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.07] p-5">
              <div className="min-w-0">
                <p className="mono-label">File preview</p>
                <h3 className="mt-1 truncate font-mono text-sm text-white">{selected || 'No file selected'}</h3>
              </div>
              {selected ? (
                <div className="flex flex-wrap items-center gap-2">
                  <Button size="sm" variant="ghost" onClick={() => void copyPath()}>
                    {copied ? <Check className="h-3.5 w-3.5 text-forge-success" /> : <Copy className="h-3.5 w-3.5" />}
                    {copied ? 'Copied' : 'Copy path'}
                  </Button>
                  <a
                    className="inline-flex items-center gap-1.5 rounded-lg border border-white/12 bg-white/[0.045] px-3 py-1.5 text-xs font-semibold text-slate-100 hover:bg-white/[0.08]"
                    href={artifactDataUrl(runId, selected)}
                    target="_blank"
                    rel="noreferrer"
                  >
                    <ExternalLink className="h-3.5 w-3.5" /> {STATIC_MODE ? 'Bundled JSON' : 'API response'}
                  </a>
                </div>
              ) : null}
            </div>
            {!selected ? (
              <div className="p-6"><EmptyState title="Select an artifact" description="Choose a file from the run directory to preview its real contents." /></div>
            ) : content.loading ? (
              <div className="p-6"><Skeleton className="h-96 w-full" /></div>
            ) : content.error ? (
              <div className="p-6"><ErrorState message={content.error} onRetry={content.reload} /></div>
            ) : !content.data ? (
              <div className="p-6"><EmptyState title="Artifact unavailable" description="This file could not be read." /></div>
            ) : (
              <div className="p-5">
                <div className="mb-4 flex flex-wrap items-center gap-3">
                  <StatusPill status={(selected.split('.').pop() ?? 'file').toUpperCase()} />
                  <span className="text-xs text-muted">{bytes(content.data.size)}</span>
                  {content.data.truncated ? <Badge tone="warning">Preview truncated</Badge> : <Badge tone="success">Full text</Badge>}
                </div>
                <pre className="max-h-[760px] overflow-auto whitespace-pre-wrap rounded-xl border border-white/[0.07] bg-ink-950/70 p-4 font-mono text-[11px] leading-6 text-slate-300">
                  {content.data.content}
                </pre>
                {content.data.truncated ? <p className="mt-3 text-xs text-forge-warning">This file exceeds the API preview limit. The API response contains the truncated text shown here.</p> : null}
              </div>
            )}
          </Panel>
        </div>
      )}
    </div>
  );
}
