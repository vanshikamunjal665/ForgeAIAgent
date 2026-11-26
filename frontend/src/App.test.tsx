import { afterEach, describe, expect, it, vi } from 'vitest';

describe('App router', () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.resetModules();
  });

  it('uses hash routing for static Spaces, where clean paths are not rewritten', async () => {
    vi.stubEnv('VITE_STATIC_MODE', '1');
    vi.resetModules();

    const { AppRouter } = await import('./App');

    expect(AppRouter.name).toBe('HashRouter');
  });

  it('uses browser routing for local API hosting', async () => {
    vi.stubEnv('VITE_STATIC_MODE', '0');
    vi.resetModules();

    const { AppRouter } = await import('./App');

    expect(AppRouter.name).toBe('BrowserRouter');
  });
});
