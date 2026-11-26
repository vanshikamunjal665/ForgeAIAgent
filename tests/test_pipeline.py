"""Offline end-to-end test of the whole factory with a stubbed local model."""

from __future__ import annotations

import re
from types import SimpleNamespace

from forgeai.config import Settings
from forgeai.critic import CriticBatch
from forgeai.generator import AgentBlueprint
from forgeai.groundability import GroundabilityVerdict
from forgeai.intake import IntakeVerdict
from forgeai.judge import JudgeBatch
from forgeai.llm import ConnectionStatus
from forgeai.pipeline import FactoryPipeline
from forgeai.schemas import AgentOutput, Topic


class StubLLM:
    """Returns valid schema objects and records every prompt without Ollama."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.calls: list[dict] = []

    def check(self) -> ConnectionStatus:
        return ConnectionStatus(available=True, model=self.settings.forgeai_model,
                                detail="stub", models=[self.settings.forgeai_model])

    def stats(self) -> dict:
        return {"api_calls": len(self.calls), "failed_calls": 0,
                "input_tokens": len(self.calls), "output_tokens": len(self.calls),
                "latency_ms": 0, "operations": [c["operation"] for c in self.calls]}

    def chat(self, system, user, schema=None, **kwargs):
        name = getattr(schema, "__name__", "")
        self.calls.append({"system": system, "user": user, "schema": schema,
                           "operation": kwargs.get("operation", ""), **kwargs})
        if name == "IntakeVerdict":
            value = IntakeVerdict(
                project_name="Test Handbook Assistant", scope="Answer questions from the handbook",
                audience="staff", tone="clear",
                must_answer=[Topic(topic="leave accrual", detail="monthly accrual rate")],
                must_refuse=["legal advice"], assumptions=[], clarification_questions=[],
                limitations=[], gaps=[],
            )
        elif name == "GroundabilityVerdict":
            value = GroundabilityVerdict(items=[], notes=[])
        elif name == "AgentBlueprint":
            value = AgentBlueprint(
                agent_name="Test Handbook Assistant",
                system_prompt="Answer only from the supplied evidence and cite it.",
                selected_tools=[], must_refuse=["legal advice"], generation_notes=[],
            )
        elif name in ("AnswerBatch", "RefusalBatch", "EvalBatch"):
            # Return nothing: the deterministic fallback must still produce >=20 real cases.
            value = SimpleNamespace(cases=[])
        elif name == "AgentOutput":
            ids = re.findall(r"\[([a-z0-9_]+#c\d+)\]", user)
            value = AgentOutput(
                answer="The documented rate is 2.083 days per month.",
                citations=[ids[0]] if ids else [], refused=False,
            )
        elif name == "JudgeBatch":
            value = JudgeBatch(results=[])
        elif name == "CriticBatch":
            value = CriticBatch(diagnoses=[])
        else:
            raise AssertionError(f"unexpected schema {name}")
        return SimpleNamespace(value=value, text="{}", input_tokens=1, output_tokens=1, latency_ms=1)


def test_find_demo_run_by_id_or_path(tmp_path):
    settings = Settings(forgeai_runs_dir=str(tmp_path / "runs"))
    run_dir = tmp_path / "demos" / "demo" / "run"
    run_dir.mkdir(parents=True)
    (run_dir / "manifest.json").write_text('{"run_id": "demo-run"}', encoding="utf-8")
    (run_dir / "agent_definition.json").write_text("{}", encoding="utf-8")
    pipeline = FactoryPipeline(settings)
    assert pipeline.find_run_dir(str(run_dir)) == run_dir.resolve()
    assert pipeline.find_run_dir("demo-run") == run_dir


def test_factory_runs_end_to_end_offline(tmp_path, monkeypatch):
    settings = Settings(
        forgeai_runs_dir=str(tmp_path / "runs"),
        forgeai_min_evals=20,
        forgeai_max_iterations=1,
    )
    source = tmp_path / "handbook.md"
    source.write_text(
        "# Leave\nShore staff accrue 2.083 days of leave per month. Unused leave does not carry over.\n\n"
        "# Hours\nThe standard work week is 40 hours. Overtime requires written approval.\n",
        encoding="utf-8",
    )
    llm = StubLLM(settings)
    monkeypatch.setattr("forgeai.pipeline.OllamaClient", lambda _settings: llm)
    result = FactoryPipeline(settings).run(
        "Build an assistant that answers handbook questions for staff.",
        [source], output_dir=tmp_path / "run",
    )

    assert result.manifest is not None and result.manifest.status == "COMPLETED"
    assert len(result.suite.cases) >= 20
    assert (result.run_dir / "agent_definition.json").exists()
    assert (result.run_dir / "final_report.md").exists()
    assert (result.run_dir / "llm_calls.jsonl").exists()
    assert "What still fails" in (result.run_dir / "final_report.md").read_text(encoding="utf-8")
    assert llm.calls and any(c["schema"].__name__ == "AgentBlueprint" for c in llm.calls)
    assert any(c["schema"].__name__ == "JudgeBatch" for c in llm.calls)
