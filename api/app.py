"""FastAPI boundary for ForgeAI. Run with: python -m uvicorn api.app:app --reload."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from secrets import token_hex
from typing import Annotated, Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from forgeai.config import PROJECT_ROOT
from forgeai.ingest import SUPPORTED_EXTENSIONS

from . import services

MAX_FILES = 20
MAX_FILE_BYTES = 15 * 1024 * 1024
UploadFiles = Annotated[list[UploadFile], File()]
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"

app = FastAPI(
    title="ForgeAI API",
    version="2.0.0",
    description="Thin HTTP boundary over the existing local ForgeAI engine.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    question: str


class RunRequest(BaseModel):
    preview_id: str
    answers: dict[str, str] = {}


def _http_error(exc: Exception) -> HTTPException:
    if isinstance(exc, FileNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    return HTTPException(status_code=400, detail=str(exc))


def _parse_answers(raw: str | None) -> dict[str, str]:
    if not raw:
        return {}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="answers must be valid JSON") from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="answers must be a JSON object")
    return {str(key): str(value) for key, value in payload.items()}


async def _save_uploads(files: list[UploadFile]) -> list[Path]:
    if not files:
        raise HTTPException(status_code=400, detail="At least one document is required")
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=400, detail=f"At most {MAX_FILES} documents are allowed")
    folder = services.UPLOAD_ROOT / "incoming" / token_hex(6)
    folder.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for upload in files:
        suffix = Path(upload.filename or "").suffix.lower()
        if suffix not in SUPPORTED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type '{suffix or '(none)'}' for {upload.filename}",
            )
        content = await upload.read()
        if not content:
            raise HTTPException(status_code=400, detail=f"{upload.filename} is empty")
        if len(content) > MAX_FILE_BYTES:
            raise HTTPException(status_code=400, detail=f"{upload.filename} exceeds 15 MB")
        safe_name = Path(upload.filename or "document").name
        destination = folder / safe_name
        destination.write_bytes(content)
        paths.append(destination)
    return paths


@app.get("/api/health")
def get_health() -> dict[str, Any]:
    return services.health()


@app.get("/api/project")
def get_project() -> dict[str, Any]:
    return services.project_info()


@app.get("/api/config")
def get_config() -> dict[str, Any]:
    return services.settings_payload()


@app.get("/api/runs")
def get_runs() -> list[dict[str, Any]]:
    return services.list_runs()


@app.get("/api/runs/{run_id}")
def get_run(run_id: str) -> dict[str, Any]:
    try:
        return services.run_detail(run_id)
    except (ValueError, FileNotFoundError) as exc:
        raise _http_error(exc) from exc


@app.get("/api/runs/{run_id}/artifacts")
def get_artifacts(run_id: str) -> list[dict[str, Any]]:
    try:
        return services.artifact_index(run_id)
    except (ValueError, FileNotFoundError) as exc:
        raise _http_error(exc) from exc


@app.get("/api/runs/{run_id}/artifacts/{artifact_path:path}")
def get_artifact(run_id: str, artifact_path: str) -> dict[str, Any]:
    try:
        return services.read_artifact(run_id, artifact_path)
    except (ValueError, FileNotFoundError) as exc:
        raise _http_error(exc) from exc


@app.post("/api/runs/{run_id}/chat")
def post_chat(run_id: str, request: ChatRequest) -> dict[str, Any]:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="A question is required")
    try:
        return services.chat(run_id, question)
    except (ValueError, FileNotFoundError) as exc:
        raise _http_error(exc) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Runner unavailable: {exc}") from exc


@app.post("/api/factory/preview")
async def post_preview(
    files: UploadFiles,
    brief: str = Form(...),
    project_name: str = Form(""),
    answers: str = Form("{}"),
) -> dict[str, Any]:
    if not brief.strip():
        raise HTTPException(status_code=400, detail="A non-empty brief is required")
    paths = await _save_uploads(files)
    try:
        return services.create_preview(
            brief, paths, _parse_answers(answers), project_name.strip() or None
        )
    except (ValueError, FileNotFoundError) as exc:
        raise _http_error(exc) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Preview unavailable: {exc}") from exc


@app.post("/api/factory/run")
def post_run(request: RunRequest) -> dict[str, Any]:
    try:
        job_id = services.start_run(request.preview_id, request.answers)
    except (ValueError, FileNotFoundError) as exc:
        raise _http_error(exc) from exc
    return {"job_id": job_id, "status": "queued"}


@app.get("/api/factory/jobs/{job_id}")
def get_job(job_id: str) -> dict[str, Any]:
    try:
        return services.job_status(job_id)
    except (ValueError, FileNotFoundError) as exc:
        raise _http_error(exc) from exc


# ---------------------------------------------------------------------------
# Hosting add-ons: Gradio UI and the production React build
# ---------------------------------------------------------------------------

if importlib.util.find_spec("gradio") is not None:
    import gradio as gr

    from .gradio_ui import build_demo

    app = gr.mount_gradio_app(app, build_demo(), path="/gradio")

if (FRONTEND_DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")


@app.get("/gradio", include_in_schema=False)
def gradio_redirect() -> RedirectResponse:
    return RedirectResponse(url="/gradio/")


@app.get("/{full_path:path}", include_in_schema=False)
def frontend(full_path: str) -> FileResponse:
    """Serve the built React app, including client-side route fallbacks."""
    if full_path.startswith(("api/", "gradio")):
        raise HTTPException(status_code=404, detail="Not found")
    root = FRONTEND_DIST.resolve()
    if full_path:
        candidate = (root / full_path).resolve()
        if candidate.is_relative_to(root) and candidate.is_file():
            return FileResponse(candidate)
    index = root / "index.html"
    if index.is_file():
        return FileResponse(index)
    raise HTTPException(status_code=404, detail="Frontend build not found; run npm run build")
