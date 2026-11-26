import type {
  ArtifactContent,
  ArtifactItem,
  ChatResponse,
  Config,
  Health,
  JobStatus,
  Preview,
  RunDetail,
  RunSummary,
} from '../types';

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

export const STATIC_MODE = import.meta.env.VITE_STATIC_MODE === '1';
const STATIC_ROOT = `${import.meta.env.BASE_URL}static-data`;

export const projectMetadataUrl = STATIC_MODE ? `${STATIC_ROOT}/project.json` : '/api/project';

export function staticArtifactPath(relativePath: string): string {
  return `${relativePath.replace(/[^A-Za-z0-9._-]+/g, '__')}.json`;
}

function staticGetPath(path: string): string | null {
  if (path === '/api/health') return `${STATIC_ROOT}/health.json`;
  if (path === '/api/project') return `${STATIC_ROOT}/project.json`;
  if (path === '/api/config') return `${STATIC_ROOT}/config.json`;
  if (path === '/api/runs') return `${STATIC_ROOT}/runs.json`;

  const prefix = '/api/runs/';
  if (!path.startsWith(prefix)) return null;
  const remainder = path.slice(prefix.length);
  const separator = remainder.indexOf('/');
  if (separator < 0) return `${STATIC_ROOT}/runs/${remainder}.json`;

  const runId = remainder.slice(0, separator);
  const tail = remainder.slice(separator + 1);
  if (tail === 'artifacts') return `${STATIC_ROOT}/runs/${runId}/artifacts.json`;
  if (tail.startsWith('artifacts/')) {
    let artifactPath = tail.slice('artifacts/'.length);
    try {
      artifactPath = decodeURIComponent(artifactPath);
    } catch {
      // Keep the literal path when it is not percent-encoded.
    }
    return `${STATIC_ROOT}/runs/${runId}/artifacts/${staticArtifactPath(artifactPath)}`;
  }
  return null;
}

export function artifactDataUrl(runId: string, path: string): string {
  const apiPath = `/api/runs/${encodeURIComponent(runId)}/artifacts/${path}`;
  return STATIC_MODE ? staticGetPath(apiPath) ?? apiPath : apiPath;
}

async function readResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const payload = (await response.json()) as { detail?: string };
      if (payload.detail) detail = payload.detail;
    } catch {
      // Keep the status-only message when the server did not return JSON.
    }
    throw new ApiError(detail, response.status);
  }
  return (await response.json()) as T;
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  if (STATIC_MODE) {
    if (!init?.method || init.method === 'GET') {
      const staticPath = staticGetPath(path);
      if (!staticPath) {
        throw new ApiError('This endpoint is not available in the static Space.', 404);
      }
      let response: Response;
      try {
        response = await fetch(staticPath);
      } catch {
        throw new ApiError('Could not load bundled artifact data.', 0);
      }
      return readResponse<T>(response);
    }
    throw new ApiError(
      'Live factory and chat actions are disabled in the static Space. Run the FastAPI + Ollama stack locally to use them.',
      0,
    );
  }

  let response: Response;
  try {
    response = await fetch(path, init);
  } catch {
    throw new ApiError('Could not reach the ForgeAI API. Start the API server first.', 0);
  }
  return readResponse<T>(response);
}

export const api = {
  health: () => apiFetch<Health>('/api/health'),
  project: () => apiFetch<{ name: string; version: string; local_only: boolean; readme_available: boolean }>('/api/project'),
  config: () => apiFetch<Config>('/api/config'),
  runs: () => apiFetch<RunSummary[]>('/api/runs'),
  run: (runId: string) => apiFetch<RunDetail>(`/api/runs/${encodeURIComponent(runId)}`),
  artifacts: (runId: string) => apiFetch<ArtifactItem[]>(`/api/runs/${encodeURIComponent(runId)}/artifacts`),
  artifact: (runId: string, path: string) =>
    apiFetch<ArtifactContent>(`/api/runs/${encodeURIComponent(runId)}/artifacts/${path}`),
  chat: (runId: string, question: string) =>
    apiFetch<ChatResponse>(`/api/runs/${encodeURIComponent(runId)}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    }),
  preview: (brief: string, files: File[], answers: Record<string, string>, projectName: string) => {
    const body = new FormData();
    body.append('brief', brief);
    body.append('project_name', projectName);
    body.append('answers', JSON.stringify(answers));
    files.forEach((file) => body.append('files', file));
    return apiFetch<Preview>('/api/factory/preview', { method: 'POST', body });
  },
  startRun: (previewId: string, answers: Record<string, string>) =>
    apiFetch<{ job_id: string; status: string }>('/api/factory/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ preview_id: previewId, answers }),
    }),
  job: (jobId: string) => apiFetch<JobStatus>(`/api/factory/jobs/${encodeURIComponent(jobId)}`),
};
