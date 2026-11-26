"""Fast offline tests: no Ollama server required."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from forgeai.config import Settings
from forgeai.critic import classify_failure
from forgeai.evalgen import EvaluationGenerator, ProposedCase
from forgeai.ingest import Ingestion
from forgeai.judge import HybridJudge
from forgeai.prompts import available_prompts, render
from forgeai.retrieval import RetrievalEngine
from forgeai.runner import AgentResponse, GeneratedAgent
from forgeai.schemas import (
    AgentDefinition,
    AgentOutput,
    CaseResult,
    Chunk,
    EvalCase,
    EvalSuite,
    GroundabilityReport,
    Manifest,
    OutputContract,
    Requirements,
    RetrievalConfig,
    Scorecard,
    ToolCall,
    Topic,
)
from forgeai.tools import execute_tool, select_tools
from forgeai.utils import contains_fact


class FakeLLM:
    """Schema-aware stub: records prompts and returns deterministic objects."""

    def __init__(self, **overrides):
        self.calls: list[dict] = []
        self.overrides = overrides

    def chat(self, system, user, schema=None, **kwargs):
        self.calls.append({"system": system, "user": user, "schema": schema, **kwargs})
        name = getattr(schema, "__name__", "")
        if name in self.overrides:
            value = self.overrides[name]
        elif name == "AgentOutput":
            value = AgentOutput(
                answer="Shore staff accrue 2.083 days of leave per month [handbook#c001].",
                citations=["handbook#c001"],
                refused=False,
            )
        elif name == "ToolCall":
            value = ToolCall(tool="none", args={})
        else:
            raise AssertionError(f"unexpected schema {name}")
        return SimpleNamespace(value=value, text="{}", input_tokens=1, output_tokens=1, latency_ms=1)


def make_settings(tmp_path: Path) -> Settings:
    return Settings(
        forgeai_runs_dir=str(tmp_path / "runs"),
        forgeai_min_evals=20,
        forgeai_max_iterations=3,
        forgeai_chunk_chars=400,
        forgeai_chunk_overlap=60,
    )


def test_ingestion_and_retrieval(tmp_path):
    source = tmp_path / "handbook.md"
    source.write_text(
        "# Leave\nShore staff accrue 2.083 days of leave per month.\n\n"
        "# Hours\nThe standard work week is 40 hours.\n",
        encoding="utf-8",
    )
    csv_path = tmp_path / "catalogue.csv"
    csv_path.write_text("part_id,price\nBRG-6204,12.50\n", encoding="utf-8")
    settings = make_settings(tmp_path)
    result = Ingestion(settings).ingest([source, csv_path], tmp_path / "work")
    assert result.stats["usable_document_count"] == 2
    assert len(result.chunks) >= 2
    assert all(chunk.chunk_id.startswith(chunk.doc_id + "#c") for chunk in result.chunks)
    hits = RetrievalEngine(result.chunks, settings).retrieve("leave accrual per month", top_k=2)
    assert hits and "2.083" in hits[0].chunk.text
    assert (tmp_path / "work" / "documents").exists()


def test_tool_selection_only_when_needed():
    requirements = Requirements(
        project_name="hr", scope="HR policy", audience="shore staff", tone="clear",
        must_answer=[Topic(topic="leave accrual")], must_refuse=["payroll advice"],
    )
    hr_docs = [SimpleNamespace(doc_id="a", filename="handbook.md", kind="md")]
    assert select_tools("HR policy assistant for shore staff", requirements, hr_docs) == {}

    spares_docs = [SimpleNamespace(doc_id="b", filename="catalogue.csv", kind="csv")]
    selected = select_tools(
        "Answer catalogue stock lookups and calculate order totals", requirements, spares_docs
    )
    assert "csv_lookup" in selected
    assert "calculator" in selected
    assert "http_get" not in selected
    assert "current_date" not in selected


def test_tool_execution_is_safe():
    result = execute_tool("calculator", {"expr": "2*(3+4)"}, context={})
    assert result["ok"] and float(result["data"]["value"]) == 14
    bad = execute_tool("calculator", {"expr": "__import__('os')"}, context={})
    assert not bad["ok"]
    unknown = execute_tool("weather", {}, context={})
    assert not unknown["ok"]


def test_eval_validation_rejects_unsupported_fact():
    source_text = {"a": "The leave accrual rate is 2.083 days per month."}
    good = ProposedCase(
        category="answerable", question="What is the monthly leave accrual rate?",
        expected_sources=["a"], key_facts=["2.083 days per month"], should_refuse=False,
    )
    ok, _ = EvaluationGenerator._validate(good, "answerable", {"a"}, source_text, set())
    assert ok
    bad = good.model_copy(update={"key_facts": ["40 days of leave"]})
    ok, reason = EvaluationGenerator._validate(bad, "answerable", {"a"}, source_text, set())
    assert not ok and "not in source" in reason
    assert contains_fact(source_text["a"], "2.083 days per month")


def test_intake_caps_clarifying_questions():
    from forgeai.intake import IntakeInterviewer, IntakeVerdict

    verdict = IntakeVerdict(
        project_name="Test", scope="Scope", audience="Users", tone="Clear",
        must_answer=[Topic(topic="topic")], must_refuse=["outside scope"],
        assumptions=[], limitations=[], gaps=[],
        clarification_questions=[f"Question {i}?" for i in range(8)],
    )
    llm = FakeLLM(IntakeVerdict=verdict)
    ingestion = SimpleNamespace(chunks=[], documents=[])
    requirements = IntakeInterviewer(llm, make_settings(Path("."))).run("brief", ingestion)
    assert len(requirements.clarification_questions) == 5
    assert "unattended" in " ".join(requirements.limitations)


def test_groundability_uses_all_top_hits():
    from forgeai.groundability import GroundabilityGuard

    class Retrieval:
        @staticmethod
        def retrieve(query, top_k=3):
            return [
                SimpleNamespace(
                    chunk=Chunk(doc_id="policy", chunk_id="policy#c000",
                                text="## Refusal boundaries for the assistant", index=0),
                    score=0.11,
                ),
                SimpleNamespace(
                    chunk=Chunk(doc_id="catalogue", chunk_id="catalogue#c000",
                                text="Columns: part_id, description, unit_price_usd. "
                                     "Row 1: part_id=BRG-6204, description=Deep Groove Ball Bearing.",
                                index=1),
                    score=0.10,
                ),
            ]

    class NoCallLLM:
        def chat(self, *args, **kwargs):
            raise AssertionError("supported topic must not need model adjudication")

    requirements = Requirements(
        project_name="p", scope="s", audience="a", tone="t",
        must_answer=[Topic(topic="Part ID lookup and description retrieval")],
    )
    report = GroundabilityGuard(NoCallLLM(), make_settings(Path("."))).analyse(
        "brief", requirements, Retrieval()
    )
    assert report.status == "SUPPORTED"
    assert report.evidence_matrix[0].best_doc_id == "catalogue"
    assert not report.unsupported_topics


def test_eval_repair_creates_category_diversity():
    source_text = {
        "a": "The supplier states that lead time is 14 days from order.",
        "b": "Procurement notes confirm that lead time is 14 days from order.",
    }
    for category in ("ambiguous", "cross_document"):
        candidate = ProposedCase(
            category=category,
            question="What lead time is documented for the order?",
            expected_sources=[],
            key_facts=["lead time is 14 days"],
        )
        EvaluationGenerator._repair_case(candidate, category, {"a", "b"}, source_text)
        ok, reason = EvaluationGenerator._validate(
            candidate, category, {"a", "b"}, source_text, set()
        )
        assert ok, reason
        assert len(candidate.expected_sources) >= (2 if category == "cross_document" else 1)


def test_eval_repair_and_tiny_corpus_fallback():
    text = "# Leave\nShore staff accrue 2.083 days of leave per month. Unused leave does not carry over."
    candidate = ProposedCase(
        category="ambiguous",
        question="What is the accrual rate for shore staff?",
        expected_sources=[],
        key_facts=["2.083 days of leave per month"],
    )
    EvaluationGenerator._repair_case(candidate, "ambiguous", {"a"}, {"a": text})
    assert candidate.expected_sources == ["a"]
    assert "Repaired" in candidate.rationale

    ingestion = SimpleNamespace(
        chunks=[Chunk(doc_id="a", chunk_id="a#c000", text=text, index=0)]
    )
    cases: list = []
    added = EvaluationGenerator._top_up(
        cases, set(), 20,
        Requirements(project_name="p", scope="s", audience="a", tone="t",
                     must_refuse=["legal advice"]),
        ingestion, {"a": text},
    )
    assert added >= 20
    assert any(case.category == "answerable" for case in cases)
    assert all(case.key_facts or case.should_refuse for case in cases)
    assert len({case.question for case in cases}) == len(cases)


def test_deterministic_judge_boundaries():
    case = EvalCase(
        case_id="E001", category="answerable", question="What is the accrual?",
        expected_sources=["a"], key_facts=["2.083 days per month"], should_refuse=False,
    )
    response = AgentResponse(
        agent_name="test", answer="2.083 days per month [a#c001].",
        citations=["a#c001"], retrieved_sources=["a"],
        evidence_text="[a#c001] (a) The leave accrual rate is 2.083 days per month.",
    )
    definition = AgentDefinition(
        agent_id="a", agent_name="test", system_prompt="test",
        retrieval_config=RetrievalConfig(), output_contract=OutputContract(),
    )
    det = HybridJudge._deterministic(case, response, definition)
    assert det["refusal_correct"] and det["fact_coverage"] == 1.0 and det["grounded"]
    assert det["score"] >= 0.9
    refused = response.model_copy(update={"refused": True})
    det_refused = HybridJudge._deterministic(case, refused, definition)
    assert not det_refused["refusal_correct"]


def test_classify_failure_categories():
    base = CaseResult(
        case_id="E001", category="answerable", question="q", passed=False,
        deterministic_score=0.2, final_score=0.2, grounded=True, fact_coverage=1.0,
        refusal_correct=True, contract_valid=True, retrieved_sources=["other"],
    )
    assert classify_failure(base, ["wanted"])[0] == "RETRIEVAL_MISS"
    wrong_refusal = base.model_copy(update={"refusal_correct": False})
    assert classify_failure(wrong_refusal, ["wanted"])[0] == "WRONG_REFUSAL"
    hallucination = base.model_copy(update={"retrieved_sources": ["wanted"], "grounded": False})
    assert classify_failure(hallucination, ["wanted"])[0] == "HALLUCINATION"


def test_runner_uses_generated_prompt_only(tmp_path):
    definition = AgentDefinition(
        agent_id="a", agent_name="Custom Answers", system_prompt="YOU ARE A CUSTOM SH IP SUPPLIES ASSISTANT",
        retrieval_config=RetrievalConfig(), output_contract=OutputContract(),
        selected_tools=[],
    )
    chunks = [Chunk(doc_id="a", chunk_id="a#c001", text="A part costs 12.50 USD.", index=0)]
    llm = FakeLLM()
    agent = GeneratedAgent(definition, chunks, llm, make_settings(tmp_path))
    response = agent.answer("What does a part cost?")
    assert response.answer and not response.error
    system = llm.calls[0]["system"]
    assert "CUSTOM SH IP SUPPLIES ASSISTANT" in system
    assert "leave policy" not in system.lower()


def test_all_prompt_templates_render():
    values = {
        "max_questions": 5, "brief": "b", "inventory": "i", "answers": "a", "project_name": "p",
        "matrix": "m", "scope": "s", "must_refuse": "r", "ground_status": "SUPPORTED",
        "unsupported": "none", "requirements": "{}", "tools": "t", "top_k": 5, "threshold": 0.03,
        "chunk_chars": 1100, "overlap": 150, "refusal_phrase": "Not covered.", "quota": "answerable x 1",
        "doc_ids": "a", "excerpts": "e", "topics": "t", "audience": "u", "criteria_order": "grounding",
        "cases": "c", "question": "q",
    }
    for name in available_prompts():
        rendered = render(name, **values)
        assert "${" not in rendered and rendered.strip()


def test_report_states_remaining_failures(tmp_path):
    manifest = Manifest(run_id="r", brief="b", model="m", base_url="u")
    requirements = Requirements(project_name="p", scope="s", audience="a", tone="t")
    ground = GroundabilityReport(status="SUPPORTED")
    definition = AgentDefinition(agent_id="a", agent_name="a", system_prompt="s")
    suite = EvalSuite()
    case = CaseResult(
        case_id="E001", category="answerable", question="q", passed=False,
        deterministic_score=0.4, final_score=0.4, grounded=False, fact_coverage=0.2,
        refusal_correct=True, contract_valid=False, issues=["missing expected facts"],
    )
    final = Scorecard(stage="final", total_cases=1, passed_cases=0, overall_score=0.4, cases=[case])
    initial = Scorecard(stage="initial", total_cases=1, passed_cases=0, overall_score=0.3, cases=[case])
    from forgeai.report import write_report

    path = write_report(
        tmp_path, manifest=manifest, brief="b", requirements=requirements, groundability=ground,
        definition=definition, tools={}, suite=suite, initial=initial, final=final,
        iterations=[], llm=FakeLLM(),
    )
    text = path.read_text(encoding="utf-8")
    assert "What still fails" in text and "E001" in text and "NOT READY" in text
