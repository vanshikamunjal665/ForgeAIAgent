import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const here = dirname(fileURLToPath(import.meta.url));
const frontendRoot = resolve(here, '..');
const repoRoot = resolve(frontendRoot, '..');
const apiBase = 'http://127.0.0.1:8000';
const webBase = 'http://127.0.0.1:5173';
const chromePath = process.env.CHROME_PATH ?? 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';

if (!existsSync(chromePath)) {
  throw new Error(`Chrome executable not found at ${chromePath}. Set CHROME_PATH to override.`);
}

const python = process.env.PYTHON ?? 'python';
let startupLog = '';
const collect = (chunk) => { startupLog = `${startupLog}${chunk}`.slice(-4000); };

const api = spawn(python, ['-m', 'uvicorn', 'api.app:app', '--host', '127.0.0.1', '--port', '8000'], {
  cwd: repoRoot,
  windowsHide: true,
  stdio: ['ignore', 'pipe', 'pipe'],
});
api.stdout.on('data', collect);
api.stderr.on('data', collect);

const web = spawn(process.execPath, [
  join(frontendRoot, 'node_modules', 'vite', 'bin', 'vite.js'),
  '--host', '127.0.0.1',
  '--port', '5173',
], {
  cwd: frontendRoot,
  windowsHide: true,
  stdio: ['ignore', 'pipe', 'pipe'],
});
web.stdout.on('data', collect);
web.stderr.on('data', collect);

let browser;
try {
  const waitFor = async (url, label) => {
    for (let attempt = 0; attempt < 80; attempt += 1) {
      try {
        const response = await fetch(url, { signal: AbortSignal.timeout(10000) });
        if (response.ok) return response;
      } catch {
        // Server is still starting.
      }
      await delay(500);
    }
    throw new Error(`${label} did not become ready at ${url}\n${startupLog}`);
  };

  await waitFor(`${apiBase}/api/project`, 'API');
  await waitFor(webBase, 'Vite');

  const runs = await (await fetch(`${apiBase}/api/runs`)).json();
  const runId = runs[0]?.run_id;
  assert.ok(runId, 'No persisted run was returned by the API');

  browser = await chromium.launch({
    executablePath: chromePath,
    headless: true,
    args: ['--no-sandbox'],
  });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const pageErrors = [];
  page.on('pageerror', (error) => pageErrors.push(error.message));

  await page.goto(webBase, { waitUntil: 'networkidle' });
  assert.match(await page.locator('h1').first().innerText(), /Build Agents/);
  assert.equal(
    await page.locator('svg[aria-label^="ForgeAI pipeline"]').isVisible(),
    true,
    'Pipeline visual is not rendered',
  );
  await page.getByText('0.862', { exact: true }).first().waitFor({ timeout: 15000 });

  await page.getByRole('link', { name: /Launch Factory/i }).first().click();
  await page.waitForURL('**/app');
  await page.getByText('Factory overview').waitFor();

  await page.getByRole('link', { name: 'Playground', exact: true }).click();
  await page.waitForURL('**/app/playground');
  await page.getByText('Run the generated agent').waitFor();

  await page.goto(`${webBase}/app/evaluation?run=${encodeURIComponent(runId)}`, { waitUntil: 'networkidle' });
  await page.getByText('Case results').waitFor();
  await page.getByText('Iteration log').waitFor();

  await page.goto(
    `${webBase}/app/artifacts?run=${encodeURIComponent(runId)}&artifact=final_report.md`,
    { waitUntil: 'networkidle' },
  );
  await page.getByText('final_report.md').first().waitFor();
  await page.getByText('Full text').waitFor();

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${webBase}/app`, { waitUntil: 'networkidle' });
  await page.getByRole('button', { name: 'Open workspace navigation' }).click();
  await page.getByRole('navigation', { name: 'Workspace' }).first().waitFor();

  assert.deepEqual(pageErrors, [], `Browser page errors: ${pageErrors.join(' | ')}`);
  console.log(`BROWSER_SMOKE: PASS | run=${runId} | desktop + mobile navigation | no page errors`);
} finally {
  if (browser) await browser.close();
  api.kill();
  web.kill();
}
