"""Contract tests for the API boundary; all engine calls are stubbed."""

from __future__ import annotations

import json
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from api import services
from api.app import app

client = TestClient(app)


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


@pytest.fixture()
def run_dir(tmp_path: Path) -> Path:
    root = tmp_path / "forgeai-test-000001"
    write_json(root / "manifest.json", {
        "run_id": "forgeai-test-000001",
        "brief": "Test brief",
        "model": "qwen3.5:4b",
        "status": "COMPLETED",
        "notes": ["test"],
    })
    write_json(root / "agent_definition.json", {"agent_id": "agt_test", "agent_name": "Test Agent"})
    write_json(root / "input" / "requirements.json", {"project_name": "Test", "must_refuse": []})
    write_json(root / "groundability.json", {"status": "SUPPORTED", "evidence_matrix": []})
    write_json(root / "final_scorecard.json", {"overall_score": 0.9, "passed_cases": 18, "total_cases": 20})
    write_json(root / "iteration_logs" / "iteration_1.json", {"iteration": 1, "score_before": 0.8, "score_after": 0.9})
    (root / "final_report.md").write_text("# Report\n\nReal artifact text.", encoding="utf-8")
    (root / ".env").write_text("SECRET=do-not-expose", encoding="utf-8")
    return root


def test_health_config_project_are_real_contracts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(services, "health", lambda: {"available": True, "model": "qwen3.5:4b"})
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["available"] is True

    config = client.get("/api/config").json()
    assert config["backend"] == "Ollama"
    assert config["mutable_at_runtime"] is False
    assert {tool["name"] for tool in config["tools"]} >= {"csv_lookup", "calculator"}

    project = client.get("/api/project").json()
    assert project["local_only"] is True


def test_list_runs_uses_pipeline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        services.FactoryPipeline,
        "list_runs",
        lambda self: [{"run_id": "forgeai-x", "status": "COMPLETED", "score": 0.8}],
    )
    payload = client.get("/api/runs").json()
    assert payload[0]["run_id"] == "forgeai-x"
    assert payload[0]["detail_url"] == "/api/runs/forgeai-x"


def test_run_detail_reads_actual_artifacts(
    monkeypatch: pytest.MonkeyPatch, run_dir: Path
) -> None:
    monkeypatch.setattr(
        "forgeai.pipeline.FactoryPipeline.find_run_dir", lambda self, _run_id: run_dir
    )
    detail = client.get("/api/runs/forgeai-test-000001")
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["status"] == "COMPLETED"
    assert payload["final"]["overall_score"] == 0.9
    assert payload["iterations"][0]["iteration"] == 1
    assert "Real artifact text." in payload["report"]


def test_artifact_index_and_preview_are_path_safe(
    monkeypatch: pytest.MonkeyPatch, run_dir: Path
) -> None:
    monkeypatch.setattr(
        "forgeai.pipeline.FactoryPipeline.find_run_dir", lambda self, _run_id: run_dir
    )
    listing = client.get("/api/runs/forgeai-test-000001/artifacts").json()
    paths = {item["path"] for item in listing}
    assert "final_report.md" in paths
    assert "iteration_logs/iteration_1.json" in paths
    assert ".env" not in paths

    artifact = client.get("/api/runs/forgeai-test-000001/artifacts/final_report.md")
    assert artifact.status_code == 200
    assert "Real artifact text." in artifact.json()["content"]

    blocked = client.get("/api/runs/forgeai-test-000001/artifacts/..%2F.env")
    assert blocked.status_code in {400, 404}


def test_chat_delegates_to_existing_runner(
    monkeypatch: pytest.MonkeyPatch, run_dir: Path
) -> None:
    monkeypatch.setattr(
        "forgeai.pipeline.FactoryPipeline.find_run_dir", lambda self, _run_id: run_dir
    )
    fake_response = SimpleNamespace(
        model_dump=lambda mode="json": {
            "agent_name": "Test Agent",
            "answer": "Grounded answer",
            "citations": ["doc#c001"],
            "refused": False,
            "tool_used": "none",
            "tool_results": {},
            "error": "",
        }
    )
    monkeypatch.setattr(services, "GeneratedAgent", SimpleNamespace(load=lambda *a, **k: SimpleNamespace(answer=lambda _q: fake_response)))
    response = client.post(
        "/api/runs/forgeai-test-000001/chat", json={"question": "What is covered?"}
    )
    assert response.status_code == 200
    assert response.json()["citations"] == ["doc#c001"]

    empty = client.post("/api/runs/forgeai-test-000001/chat", json={"question": "  "})
    assert empty.status_code == 400


def test_preview_uses_real_stages_and_exposes_blocked_state(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    source = tmp_path / "policy.md"
    source.write_text("# Policy\n\nAll answers come from this document.", encoding="utf-8")

    ingestion = SimpleNamespace(
        chunks=[SimpleNamespace(chunk_id="c001", doc_id="policy", text="text", section="Policy", index=0)],
        documents=[SimpleNamespace(model_dump=lambda mode="json": {"doc_id": "policy", "filename": "policy.md"})],
        stats={"chunk_count": 1},
        copied_files={},
    )
    requirements = SimpleNamespace(
        clarification_questions=["Who is the audience?"],
        must_answer=[],
        model_dump=lambda mode="json": {"project_name": "Test", "clarification_questions": ["Who is the audience?"]},
    )
    groundability = SimpleNamespace(
        status="BLOCKED",
        unsupported_topics=["live stock"],
        model_dump=lambda mode="json": {"status": "BLOCKED", "unsupported_topics": ["live stock"]},
    )
    monkeypatch.setattr(services, "UPLOAD_ROOT", tmp_path / "uploads")
    monkeypatch.setattr(services, "OllamaClient", lambda *a, **k: object())
    monkeypatch.setattr(services, "Ingestion", lambda *a, **k: SimpleNamespace(ingest=lambda *p, **kw: ingestion))
    monkeypatch.setattr(services, "RetrievalEngine", lambda *a, **k: object())
    monkeypatch.setattr(services, "IntakeInterviewer", lambda *a, **k: SimpleNamespace(run=lambda *p, **kw: requirements))
    monkeypatch.setattr(services, "GroundabilityGuard", lambda *a, **k: SimpleNamespace(analyse=lambda *p, **kw: groundability))

    with source.open("rb") as handle:
        response = client.post(
            "/api/factory/preview",
            data={"brief": "Build an agent", "answers": json.dumps({"Who is the audience?": "staff"})},
            files={"files": ("policy.md", handle, "text/markdown")},
        )
    assert response.status_code == 200
    payload = response.json()
    assert payload["preview_id"].startswith("prev_")
    assert payload["groundability"]["status"] == "BLOCKED"
    assert payload["questions"] == ["Who is the audience?"]


def test_job_emits_real_pipeline_events(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    preview_dir = tmp_path / "uploads" / "prev_abc123"
    preview_dir.mkdir(parents=True)
    (preview_dir / "policy.md").write_text("text", encoding="utf-8")
    write_json(preview_dir / "metadata.json", {
        "brief": "Build an agent", "files": ["policy.md"], "answers": {}, "project_name": ""
    })
    monkeypatch.setattr(services, "UPLOAD_ROOT", tmp_path / "uploads")

    def fake_run(self: object, brief: str, documents: list[Path], **kwargs: object) -> object:
        callback = kwargs["progress_callback"]
        assert callable(callback)
        callback("DOCUMENTS", "1 usable document(s)", 16)
        callback("COMPLETE", "Artifacts written", 100)
        return SimpleNamespace(
            run_id="forgeai-job-000001",
            run_dir=tmp_path / "run",
            definition=SimpleNamespace(agent_name="Test Agent"),
            model="qwen3.5:4b",
            initial=SimpleNamespace(overall_score=0.8),
            final=SimpleNamespace(overall_score=0.9),
            iterations=[1],
            suite=SimpleNamespace(cases=[1, 2]),
        )

    monkeypatch.setattr(services.FactoryPipeline, "run", fake_run)
    job_id = client.post(
        "/api/factory/run", json={"preview_id": "prev_abc123", "answers": {}}
    ).json()["job_id"]
    status = None
    for _ in range(200):
        status = client.get(f"/api/factory/jobs/{job_id}").json()
        if status["status"] in {"completed", "failed"}:
            break
        time.sleep(0.01)
    assert status is not None
    assert status["status"] == "completed"
    assert [event["stage"] for event in status["events"]] == ["DOCUMENTS", "COMPLETE"]
    assert status["result"]["run_id"] == "forgeai-job-000001"


def test_job_reports_failure_without_faking_success(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    preview_dir = tmp_path / "uploads" / "prev_fail01"
    preview_dir.mkdir(parents=True)
    (preview_dir / "policy.md").write_text("text", encoding="utf-8")
    write_json(preview_dir / "metadata.json", {
        "brief": "Build an agent", "files": ["policy.md"], "answers": {}
    })
    monkeypatch.setattr(services, "UPLOAD_ROOT", tmp_path / "uploads")

    def failing_run(*_args: object, **_kwargs: object) -> None:
        raise ValueError("Groundability guard blocked the brief")

    monkeypatch.setattr(services.FactoryPipeline, "run", failing_run)
    job_id = client.post(
        "/api/factory/run", json={"preview_id": "prev_fail01", "answers": {}}
    ).json()["job_id"]
    status = None
    for _ in range(200):
        status = client.get(f"/api/factory/jobs/{job_id}").json()
        if status["status"] in {"completed", "failed"}:
            break
        time.sleep(0.01)
    assert status is not None
    assert status["status"] == "failed"
    assert "blocked" in status["error"]
    assert status["result"] is None


def test_preview_to_run_uses_persisted_uploaded_documents(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    source = tmp_path / "assets.md"
    source.write_text("# IT Assets\n\nDevices are issued to employees.", encoding="utf-8")
    monkeypatch.setattr(services, "UPLOAD_ROOT", tmp_path / "uploads")
    monkeypatch.setattr(services, "OllamaClient", lambda *a, **k: object())

    requirements = SimpleNamespace(
        clarification_questions=[],
        model_dump=lambda mode="json": {"project_name": "Acme", "clarification_questions": []},
    )
    groundability = SimpleNamespace(
        status="SUPPORTED",
        model_dump=lambda mode="json": {"status": "SUPPORTED"},
    )
    monkeypatch.setattr(services, "RetrievalEngine", lambda *a, **k: object())
    monkeypatch.setattr(
        services,
        "IntakeInterviewer",
        lambda *a, **k: SimpleNamespace(run=lambda *p, **kw: requirements),
    )
    monkeypatch.setattr(
        services,
        "GroundabilityGuard",
        lambda *a, **k: SimpleNamespace(analyse=lambda *p, **kw: groundability),
    )

    captured: dict[str, object] = {}

    def fake_run(self: object, brief: str, documents: list[Path], **kwargs: object) -> object:
        captured["brief"] = brief
        captured["documents"] = list(documents)
        return SimpleNamespace(
            run_id="forgeai-job-000002",
            run_dir=tmp_path / "run",
            definition=SimpleNamespace(agent_name="IT Asset Assistant"),
            model="qwen3.5:4b",
            initial=SimpleNamespace(overall_score=0.7),
            final=SimpleNamespace(overall_score=0.8),
            iterations=[1],
            suite=SimpleNamespace(cases=[1]),
        )

    monkeypatch.setattr(services.FactoryPipeline, "run", fake_run)

    with source.open("rb") as handle:
        preview = client.post(
            "/api/factory/preview",
            data={"brief": "Build an IT asset assistant"},
            files={"files": ("assets.md", handle, "text/markdown")},
        )
    assert preview.status_code == 200, preview.text
    preview_id = preview.json()["preview_id"]

    start = client.post(
        "/api/factory/run", json={"preview_id": preview_id, "answers": {}}
    )
    assert start.status_code == 200, start.text

    status = None
    for _ in range(200):
        status = client.get(f"/api/factory/jobs/{start.json()['job_id']}").json()
        if status["status"] in {"completed", "failed"}:
            break
        time.sleep(0.01)
    assert status is not None
    assert status["status"] == "completed", status["error"]

    documents = captured["documents"]
    assert isinstance(documents, list) and documents
    assert all(path.is_file() for path in documents)
    assert "Devices are issued" in documents[0].read_text(encoding="utf-8")


def test_legacy_preview_finds_ingested_copy(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    preview_dir = tmp_path / "uploads" / "prev_legacy01"
    documents_dir = preview_dir / "documents"
    documents_dir.mkdir(parents=True)
    (documents_dir / "IT_Asset_Policy.md").write_text(
        "Return devices to the IT Helpdesk.", encoding="utf-8"
    )
    write_json(preview_dir / "metadata.json", {
        "brief": "Build an IT asset assistant",
        "files": ["IT Asset Policy.md"],
        "answers": {},
        "project_name": "",
    })
    monkeypatch.setattr(services, "UPLOAD_ROOT", tmp_path / "uploads")

    captured: dict[str, object] = {}

    def fake_run(self: object, brief: str, documents: list[Path], **kwargs: object) -> object:
        captured["documents"] = list(documents)
        return SimpleNamespace(
            run_id="forgeai-job-000003",
            run_dir=tmp_path / "run",
            definition=SimpleNamespace(agent_name="Legacy Assistant"),
            model="qwen3.5:4b",
            initial=SimpleNamespace(overall_score=0.7),
            final=SimpleNamespace(overall_score=0.8),
            iterations=[],
            suite=SimpleNamespace(cases=[1]),
        )

    monkeypatch.setattr(services.FactoryPipeline, "run", fake_run)
    start = client.post(
        "/api/factory/run", json={"preview_id": "prev_legacy01", "answers": {}}
    )
    assert start.status_code == 200, start.text

    status = None
    for _ in range(200):
        status = client.get(f"/api/factory/jobs/{start.json()['job_id']}").json()
        if status["status"] in {"completed", "failed"}:
            break
        time.sleep(0.01)
    assert status is not None
    assert status["status"] == "completed", status["error"]

    documents = captured["documents"]
    assert isinstance(documents, list) and len(documents) == 1
    assert documents[0].name == "IT_Asset_Policy.md"
