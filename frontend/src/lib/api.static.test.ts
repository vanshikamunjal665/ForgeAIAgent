import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

describe('static Space API mode', () => {
  beforeEach(() => {
    vi.resetModules();
    vi.stubEnv('VITE_STATIC_MODE', '1');
  });

  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
  });

  it('reads GET requests from bundled artifact JSON', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify([{ run_id: 'run-1' }]), { status: 200 }),
    );
    vi.stubGlobal('fetch', fetchMock);

    const { api, projectMetadataUrl } = await import('./api');
    const runs = await api.runs();

    expect(runs).toEqual([{ run_id: 'run-1' }]);
    expect(projectMetadataUrl).toBe('/static-data/project.json');
    expect(fetchMock).toHaveBeenCalledWith('/static-data/runs.json');
  });

  it('maps artifact paths to deterministic static filenames', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ path: 'input/requirements.json', content: '{}' }), { status: 200 }),
    );
    vi.stubGlobal('fetch', fetchMock);

    const { api, artifactDataUrl, staticArtifactPath } = await import('./api');
    await api.artifact('run-1', 'input/requirements.json');

    expect(staticArtifactPath('input/requirements.json')).toBe('input__requirements.json.json');
    expect(artifactDataUrl('run-1', 'input/requirements.json')).toBe(
      '/static-data/runs/run-1/artifacts/input__requirements.json.json',
    );
    expect(fetchMock).toHaveBeenCalledWith('/static-data/runs/run-1/artifacts/input__requirements.json.json');
  });

  it('refuses live actions without making a request', async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);

    const { api } = await import('./api');
    await expect(api.chat('run-1', 'question')).rejects.toThrow(/disabled in the static Space/i);
    await expect(api.preview('brief', [], {}, '')).rejects.toThrow(/disabled in the static Space/i);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
