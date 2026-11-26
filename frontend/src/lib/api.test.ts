import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, api } from './api';

function response(payload: unknown, ok = true, status = 200): Response {
  return { ok, status, json: async () => payload } as Response;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('api client', () => {
  it('surfaces the server detail message', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response({ detail: 'Invalid run id' }, false, 400)));
    await expect(api.runs()).rejects.toMatchObject({ message: 'Invalid run id', status: 400 });
  });

  it('reports connection failures clearly', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('network down')));
    await expect(api.health()).rejects.toBeInstanceOf(ApiError);
    await expect(api.health()).rejects.toMatchObject({ status: 0 });
  });

  it('posts chat questions as JSON', async () => {
    const fetchMock = vi.fn().mockResolvedValue(response({ answer: 'Grounded answer' }));
    vi.stubGlobal('fetch', fetchMock);
    const result = await api.chat('forgeai-test', 'What is covered?');
    expect(result.answer).toBe('Grounded answer');
    const [path, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(path).toBe('/api/runs/forgeai-test/chat');
    expect(init.method).toBe('POST');
    expect(JSON.parse(String(init.body))).toEqual({ question: 'What is covered?' });
  });

  it('builds multipart preview requests from real files', async () => {
    const fetchMock = vi.fn().mockResolvedValue(response({ preview_id: 'prev_test' }));
    vi.stubGlobal('fetch', fetchMock);
    const file = new File(['# Policy'], 'policy.md', { type: 'text/markdown' });
    await api.preview('Build an agent', [file], { 'Who?': 'staff' }, 'Policy Agent');
    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const body = init.body as FormData;
    expect(body.get('brief')).toBe('Build an agent');
    expect(body.get('project_name')).toBe('Policy Agent');
    expect(body.get('answers')).toBe(JSON.stringify({ 'Who?': 'staff' }));
    expect(body.getAll('files')).toHaveLength(1);
  });
});
