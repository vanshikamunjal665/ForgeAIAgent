"""Service boundary: every operation delegates to the existing ForgeAI engine.

No factory logic is reimplemented here. This module only uploads files, calls
existing pipeline stages, persists job state and reads persisted artifacts.
"""

from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Any

from forgeai.config import PROJECT_ROOT, get_settings
from forgeai.groundability import GroundabilityGuard
from forgeai.ingest import Ingestion
from forgeai.intake import IntakeInterviewer
from forgeai.llm import OllamaClient
from forgeai.pipeline import FactoryPipeline
from forgeai.retrieval import RetrievalEngine
from forgeai.runner import GeneratedAgent
from forgeai.tools import TOOL_REGISTRY
from forgeai.utils import write_json

API_ROOT = Path(__file__).resolve().parent
UPLOAD_ROOT = API_ROOT / "uploads"
PREVIEW_PREFIX = "prev_"
JOB_PREFIX = "job_"
RUN_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
ALLOWED_SUFFIXES = {".json", ".jsonl", ".md", ".txt", ".csv", ".log"}
MAX_PREVIEW_CHARS = 24_000


def _safe_run_id(run_id: str) -> str:
    if not RUN_ID_PATTERN.match(run_id or ""):
        raise ValueError("Invalid run id")
    return run_id


def _read_json(path: Path, default: Any = None) -> Any:
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return default


def health() -> dict[str, Any]:
    status = OllamaClient().check()
    return status.__dict__


def settings_payload() -> dict[str, Any]:
    settings = get_settings()
    return {
        "backend": "Ollama",
        "model": settings.forgeai_model,
        "base_url": settings.forgeai_base_url,
        "max_iterations": settings.forgeai_max_iterations,
        "min_evals": settings.forgeai_min_evals,
        "target_score": settings.forgeai_target_score,
        "max_questions": settings.forgeai_max_questions,
        "chunk_chars": settings.forgeai_chunk_chars,
        "chunk_overlap": settings.forgeai_chunk_overlap,
        "top_k": settings.forgeai_top_k,
        "retrieval_threshold": settings.forgeai_threshold,
        "judge_weight": settings.forgeai_judge_weight,
        "mutable_at_runtime": False,
        "config_source": ".env / environment variables",
        "tools": [
            {
                "name": spec.name,
                "description": spec.description,
                "when_to_use": spec.when_to_use,
                "parameters": spec.parameters,
            }
            for spec in TOOL_REGISTRY.values()
        ],
    }


def list_runs() -> list[dict[str, Any]]:
    runs = FactoryPipeline().list_runs()
    for item in runs:
        if item.get("run_id"):
            item["detail_url"] = f"/api/runs/{item['run_id']}"
    return runs


def _run_dir(run_id: str) -> Path:
    return FactoryPipeline().find_run_dir(_safe_run_id(run_id))


def run_detail(run_id: str) -> dict[str, Any]:
    run_dir = _run_dir(run_id)
    manifest = _read_json(run_dir / "manifest.json", {}) or {}
    iterations = []
    for path in sorted((run_dir / "iteration_logs").glob("iteration_*.json")):
        payload = _read_json(path, {})
        if payload:
            iterations.append(payload)
    report_path = run_dir / "final_report.md"
    report = ""
    if report_path.is_file():
        report = report_path.read_text(encoding="utf-8", errors="replace")[:MAX_PREVIEW_CHARS]
    return {
        "run_id": run_id,
        "run_dir": str(run_dir),
        "status": manifest.get("status", "UNKNOWN"),
        "error": manifest.get("error", ""),
        "brief": manifest.get("brief", ""),
        "model": manifest.get("model", ""),
        "base_url": manifest.get("base_url", ""),
        "created_at": manifest.get("created_at", ""),
        "notes": manifest.get("notes", []),
        "provider_stats": manifest.get("provider_stats", {}),
        "documents": manifest.get("documents", []),
        "requirements": _read_json(run_dir / "input" / "requirements.json", {}),
        "groundability": _read_json(run_dir / "groundability.json", {}),
        "agent": _read_json(run_dir / "agent_definition.json", {}),
        "tools": _read_json(run_dir / "tool_registry.json", {}),
        "evals": _read_json(run_dir / "generated_evals.json", {}),
        "initial": _read_json(run_dir / "initial_scorecard.json", {}),
        "final": _read_json(run_dir / "final_scorecard.json", {}),
        "iterations": iterations,
        "report": report,
    }


def artifact_index(run_id: str) -> list[dict[str, Any]]:
    run_dir = _run_dir(run_id)
    items: list[dict[str, Any]] = []
    for path in sorted(run_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in ALLOWED_SUFFIXES:
            continue
        relative = path.relative_to(run_dir).as_posix()
        if relative.startswith(".") or any(part.startswith(".") for part in Path(relative).parts):
            continue
        items.append(
            {
                "path": relative,
                "name": path.name,
                "size": path.stat().st_size,
                "kind": path.suffix.lower().lstrip("."),
            }
        )
    return items


def read_artifact(run_id: str, relative_path: str) -> dict[str, Any]:
    run_dir = _run_dir(run_id).resolve()
    candidate = (run_dir / relative_path).resolve()
    if not candidate.is_relative_to(run_dir) or candidate.suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError("Artifact path is not allowed")
    if not candidate.is_file():
        raise FileNotFoundError("Artifact not found")
    content = candidate.read_text(encoding="utf-8", errors="replace")
    return {
        "path": relative_path,
        "size": candidate.stat().st_size,
        "truncated": len(content) > MAX_PREVIEW_CHARS,
        "content": content[:MAX_PREVIEW_CHARS],
    }


def chat(run_id: str, question: str) -> dict[str, Any]:
    run_dir = _run_dir(run_id)
    manifest = _read_json(run_dir / "manifest.json", {}) or {}
    settings = get_settings().model_copy(
        update={
            "forgeai_model": manifest.get("model") or get_settings().forgeai_model,
            "forgeai_base_url": manifest.get("base_url") or get_settings().forgeai_base_url,
        }
    )
    agent = GeneratedAgent.load(run_dir, OllamaClient(settings), settings)
    response = agent.answer(question)
    return response.model_dump(mode="json")


# ---------------------------------------------------------------------------
# Preview (real intake + groundability, before a full factory run)
# ---------------------------------------------------------------------------

def create_preview(
    brief: str,
    files: list[Path],
    answers: dict[str, str] | None,
    project_name: str | None,
) -> dict[str, Any]:
    from secrets import token_hex

    preview_id = f"{PREVIEW_PREFIX}{token_hex(6)}"
    preview_dir = UPLOAD_ROOT / preview_id
    preview_dir.mkdir(parents=True, exist_ok=True)
    metadata: dict[str, Any] = {
        "preview_id": preview_id,
        "brief": brief.strip(),
        "project_name": project_name or "",
        "answers": answers or {},
        "files": [path.name for path in files],
    }
    write_json(preview_dir / "metadata.json", metadata)

    settings = get_settings()
    llm = OllamaClient(settings)
    ingestion = Ingestion(settings).ingest(files, preview_dir)
    if not ingestion.chunks:
        raise ValueError("No usable documents with extractable text were found")
    requirements = IntakeInterviewer(llm, settings).run(
        metadata["brief"], ingestion,
        answers=metadata["answers"],
        project_name=metadata["project_name"] or None,
    )
    retrieval = RetrievalEngine(ingestion.chunks, settings)
    groundability = GroundabilityGuard(llm, settings).analyse(
        metadata["brief"], requirements, retrieval
    )
    # Ingestion persists provenance-safe copies under preview_dir/documents/.
    # Record those paths so a later factory run uses the same files the preview
    # analysed, instead of assuming uploads still live at their original names.
    metadata["document_paths"] = [
        copied.relative_to(preview_dir).as_posix()
        for copied in ingestion.copied_files.values()
    ]
    write_json(preview_dir / "metadata.json", metadata)
    write_json(preview_dir / "requirements.json", requirements.model_dump(mode="json"))
    write_json(preview_dir / "groundability.json", groundability.model_dump(mode="json"))
    return {
        "preview_id": preview_id,
        "brief": metadata["brief"],
        "project_name": metadata["project_name"],
        "requirements": requirements.model_dump(mode="json"),
        "groundability": groundability.model_dump(mode="json"),
        "documents": [doc.model_dump(mode="json") for doc in ingestion.documents],
        "questions": requirements.clarification_questions,
        "stats": ingestion.stats,
    }


def get_preview(preview_id: str) -> dict[str, Any]:
    if not preview_id.startswith(PREVIEW_PREFIX) or not RUN_ID_PATTERN.match(preview_id):
        raise ValueError("Invalid preview id")
    preview_dir = UPLOAD_ROOT / preview_id
    return {
        "metadata": _read_json(preview_dir / "metadata.json", {}),
        "requirements": _read_json(preview_dir / "requirements.json", {}),
        "groundability": _read_json(preview_dir / "groundability.json", {}),
    }


def _preview_document_path(preview_dir: Path, name: str) -> Path:
    """Resolve a persisted preview document without escaping the preview directory."""
    root = preview_dir.resolve()
    suffix = re.sub(r"[^A-Za-z0-9._-]", "", Path(name).suffix)
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(name).stem).strip("._")[:80] or "document"
    documents_dir = preview_dir / "documents"
    candidates = [
        preview_dir / name,
        documents_dir / name,
        documents_dir / f"{stem}{suffix}",
        *sorted(documents_dir.glob(f"{stem}*{suffix}")),
    ]
    seen: set[Path] = set()
    for candidate in candidates:
        resolved = candidate.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        if resolved.is_relative_to(root) and resolved.is_file():
            return resolved
    raise ValueError("Uploaded documents for this preview are missing")


# ---------------------------------------------------------------------------
# Long-running factory jobs with real pipeline events
# ---------------------------------------------------------------------------

_jobs: dict[str, dict[str, Any]] = {}
_jobs_lock = threading.Lock()


def start_run(preview_id: str, answers: dict[str, str] | None) -> str:
    from secrets import token_hex

    preview = get_preview(preview_id)
    metadata = preview["metadata"] or {}
    if not metadata.get("brief"):
        raise ValueError("Preview not found")
    preview_dir = UPLOAD_ROOT / preview_id
    names = metadata.get("document_paths") or metadata.get("files") or []
    files: list[Path | str] = [
        _preview_document_path(preview_dir, name)
        for name in names
        if isinstance(name, str) and name
    ]
    if not files:
        raise ValueError("Uploaded documents for this preview are missing")

    job_id = f"{JOB_PREFIX}{token_hex(5)}"
    job: dict[str, Any] = {
        "job_id": job_id,
        "preview_id": preview_id,
        "status": "queued",
        "events": [],
        "result": None,
        "error": "",
    }
    with _jobs_lock:
        _jobs[job_id] = job

    def progress(stage: str, message: str, percent: int) -> None:
        with _jobs_lock:
            job["events"].append(
                {"stage": stage, "message": message, "percent": percent}
            )

    def work() -> None:
        with _jobs_lock:
            job["status"] = "running"
        try:
            result = FactoryPipeline().run(
                metadata["brief"],
                files,
                answers=answers or metadata.get("answers") or {},
                project_name=metadata.get("project_name") or None,
                progress_callback=progress,
            )
            with _jobs_lock:
                job["result"] = {
                    "run_id": result.run_id,
                    "run_dir": str(result.run_dir),
                    "agent": result.definition.agent_name,
                    "model": result.model,
                    "initial_score": result.initial.overall_score,
                    "final_score": result.final.overall_score,
                    "iterations": len(result.iterations),
                    "cases": len(result.suite.cases),
                    "report": str(result.run_dir / "final_report.md"),
                }
                job["status"] = "completed"
        except Exception as exc:  # noqa: BLE001 - the job boundary records real failures
            with _jobs_lock:
                job["status"] = "failed"
                job["error"] = str(exc)

    threading.Thread(target=work, name=f"forgeai-{job_id}", daemon=True).start()
    return job_id


def job_status(job_id: str) -> dict[str, Any]:
    if not job_id.startswith(JOB_PREFIX) or not RUN_ID_PATTERN.match(job_id):
        raise ValueError("Invalid job id")
    with _jobs_lock:
        job = _jobs.get(job_id)
        if job is None:
            raise FileNotFoundError("Job not found")
        return json.loads(json.dumps(job))


def project_info() -> dict[str, Any]:
    readme = PROJECT_ROOT / "README.md"
    return {
        "name": "ForgeAI",
        "version": "2.0.0",
        "engine": "forgeai",
        "local_only": True,
        "readme_available": readme.is_file(),
    }
