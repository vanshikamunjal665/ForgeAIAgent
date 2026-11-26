"""Static-Space data is a faithful bundle of real committed artifacts."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_builder():
    path = PROJECT_ROOT / "scripts" / "build_static_data.py"
    spec = importlib.util.spec_from_file_location("build_static_data", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_static_bundle_uses_only_committed_demo_runs(tmp_path: Path) -> None:
    builder = _load_builder()
    result = builder.build(tmp_path)

    assert len(result["runs"]) == 2
    health = json.loads((tmp_path / "health.json").read_text(encoding="utf-8"))
    assert health["available"] is False
    assert "not hosted here" in health["detail"]

    summaries = json.loads((tmp_path / "runs.json").read_text(encoding="utf-8"))
    assert {item["run_id"] for item in summaries} == set(result["runs"])
    assert all("demos" in Path(item["run_dir"]).parts for item in summaries)

    for item in summaries:
        run_id = item["run_id"]
        detail = json.loads((tmp_path / "runs" / f"{run_id}.json").read_text(encoding="utf-8"))
        assert detail["status"] == "COMPLETED"
        assert len(detail["final"]["cases"]) >= 20
        index = json.loads((tmp_path / "runs" / run_id / "artifacts.json").read_text(encoding="utf-8"))
        assert any(entry["path"] == "agent_definition.json" for entry in index)

    first_id = result["runs"][0]
    detail = json.loads((tmp_path / "runs" / f"{first_id}.json").read_text(encoding="utf-8"))
    source_scorecard = json.loads(
        (PROJECT_ROOT / "demos" / "hr_policy" / "run" / "final_scorecard.json").read_text(encoding="utf-8")
    )
    assert detail["final"]["overall_score"] == source_scorecard["overall_score"]

    artifact = json.loads(
        (tmp_path / "runs" / first_id / "artifacts" / "agent_definition.json.json").read_text(encoding="utf-8")
    )
    assert artifact["path"] == "agent_definition.json"
    assert "system_prompt" in artifact["content"]
