# ForgeAI web interface

A React + TypeScript + Vite frontend for the existing local ForgeAI engine. It shares one design system across the marketing site and the application workspace, and reads/writes only through the thin FastAPI layer in `../api`.

## What is real

- Run history, overview, evaluation, artifacts, demos, configuration and playground data come from persisted run directories or live engine calls.
- The factory wizard calls `/api/factory/preview` and `/api/factory/run`, then follows real pipeline events from `/api/factory/jobs/{job_id}`.
- Chat answers call the existing `GeneratedAgent` runner and display its citations, refusal state, tool activity and evidence.
- No scores, progress percentages, logs, answers or artifact contents are invented in the frontend.

## Prerequisites

- Python 3.10+ with the repository dependencies installed (`pip install -r requirements.txt`).
- Node 20+ (Vite 8 requires a recent Node LTS).
- A running local Ollama server with the configured model (default `qwen3.5:4b`).

## Run locally

From the repository root:

```powershell
python -m uvicorn api.app:app --host 127.0.0.1 --port 8000
```

From this directory:

```powershell
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` to `http://127.0.0.1:8000` during development.

Production build:

```powershell
npm run build
npm run preview
```

## Routes

| Route | Purpose |
| --- | --- |
| `/` | Product marketing site with real demo artifacts |
| `/app` | Factory overview and persisted run summary |
| `/app/factory` | Eight-step guided factory workflow |
| `/app/playground` | Live generated-agent runner |
| `/app/evaluation` | Scorecard, case results and optimizer iterations |
| `/app/runs` | Persisted run history and run detail |
| `/app/artifacts` | Read-only file explorer for a run directory |
| `/app/demos` | Guided HR and ship-spares demo walkthroughs |
| `/app/config` | Active engine configuration and tool registry |

Run selection is shareable through the `?run=<run_id>` query parameter. Demo mode also accepts `?demo=hr_policy` or `?demo=ship_spares`.

## Tests and checks

```powershell
npm test
npm run build
npm run test:e2e
```

`npm run test:e2e` starts the API and Vite servers, launches local Chrome headlessly, checks desktop and mobile navigation against real artifacts, and closes everything afterward. Set `CHROME_PATH` if Chrome is installed elsewhere.

Python API contract tests run from the repository root:

```powershell
python -m pytest -q
```

## Notes

- Uploaded files are stored under `api/uploads/` and preview state is keyed by a `prev_` id.
- Factory job status is held in memory for the lifetime of the API process; completed runs remain on disk.
- Artifact access is restricted to known text-like extensions and paths inside the selected run directory.
- The UI intentionally has no runtime settings editor; `.env` and environment variables remain the source of truth.
