"""Hosting add-on tests: production React fallback and optional Gradio UI."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import app as app_module
from api import gradio_ui, services
from api.app import app

client = TestClient(app)


def test_spa_fallback_serves_build_and_keeps_api_404s(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<div id=\"root\"></div>", encoding="utf-8")
    monkeypatch.setattr(app_module, "FRONTEND_DIST", dist)

    page = client.get("/app/evaluation?run=demo")
    assert page.status_code == 200
    assert 'id="root"' in page.text
    assert client.get("/api/not-a-route").status_code == 404


def test_gradio_ui_is_mounted() -> None:
    pytest.importorskip("gradio")
    response = client.get("/gradio", follow_redirects=False)
    assert response.status_code in {200, 302, 307}


def test_gradio_runner_delegates_to_existing_service(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pytest.importorskip("gradio")
    monkeypatch.setattr(services, "chat", lambda run_id, question: {
        "answer": f"Grounded: {question}",
        "citations": ["doc#c001"],
        "refused": False,
        "tool_results": {"csv_lookup": {"rows": 2}},
    })

    answer, citations, refused, tools, raw = gradio_ui.ask("run-1", "What is covered?")
    assert answer == "Grounded: What is covered?"
    assert citations == "doc#c001"
    assert refused == "False"
    assert "csv_lookup" in tools
    assert "Grounded" in raw


def test_gradio_factory_delegates_to_existing_service(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pytest.importorskip("gradio")
    captured: dict[str, object] = {}
    monkeypatch.setattr(
        services,
        "create_preview",
        lambda brief, files, answers, project_name: (
            captured.update(brief=brief, files=files, answers=answers, project_name=project_name)
            or {
                "preview_id": "prev_gradio01",
                "questions": ["Who is the audience?"],
                "groundability": {"status": "SUPPORTED"},
            }
        ),
    )
    monkeypatch.setattr(
        services,
        "start_run",
        lambda preview_id, answers: f"job_{preview_id}",
    )

    preview_id, payload, status = gradio_ui.analyse(
        "Build an assistant", "Acme", ["policy.md"], '{"Who is the audience?": "staff"}'
    )
    assert preview_id == "prev_gradio01"
    assert payload["questions"] == ["Who is the audience?"]
    assert "SUPPORTED" in status
    assert captured["answers"] == {"Who is the audience?": "staff"}

    job_id, run_status = gradio_ui.start_run(preview_id, "{}")
    assert job_id == "job_prev_gradio01"
    assert "queued" in run_status
