"""Validated data contracts shared by every factory stage."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class DocumentInfo(BaseModel):
    doc_id: str
    filename: str
    kind: str
    chars: int = 0
    chunk_count: int = 0
    sha256: str = ""
    note: str = ""


class Chunk(BaseModel):
    doc_id: str
    chunk_id: str
    text: str
    section: str = ""
    index: int = 0


class Topic(BaseModel):
    topic: str
    detail: str = ""
    source_hint: str = ""


class Gap(BaseModel):
    topic: str
    reason: str
    severity: Literal["blocking", "partial", "minor"] = "partial"
    resolution: str = ""


class Requirements(BaseModel):
    project_name: str
    scope: str
    audience: str
    tone: str
    must_answer: list[Topic] = Field(default_factory=list)
    must_refuse: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    clarification_questions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    gaps: list[Gap] = Field(default_factory=list)


class EvidenceItem(BaseModel):
    topic: str
    supported: bool
    best_chunk_id: str = ""
    best_doc_id: str = ""
    score: float = 0.0
    excerpt: str = ""
    note: str = ""


class GroundabilityReport(BaseModel):
    status: Literal["SUPPORTED", "PARTIAL", "BLOCKED"]
    evidence_matrix: list[EvidenceItem] = Field(default_factory=list)
    unsupported_topics: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class ToolSpec(BaseModel):
    name: str
    description: str
    when_to_use: str
    parameters: dict[str, str] = Field(default_factory=dict)


class RetrievalConfig(BaseModel):
    top_k: int = 5
    threshold: float = 0.03
    chunk_chars: int = 1100
    overlap: int = 150
    strategy: str = "paragraph"


class OutputContract(BaseModel):
    answer_field: str = "answer"
    citation_format: str = "doc_id#chunk_id"
    max_words: int = 220
    refusal_phrase: str = "Not covered in the provided documents."
    required_keys: list[str] = Field(default_factory=lambda: ["answer", "citations", "refused"])
    behaviour: str = ""


class AgentDefinition(BaseModel):
    agent_id: str
    agent_name: str
    version: str = "1"
    system_prompt: str
    retrieval_config: RetrievalConfig = Field(default_factory=RetrievalConfig)
    selected_tools: list[str] = Field(default_factory=list)
    tool_reasons: dict[str, str] = Field(default_factory=dict)
    output_contract: OutputContract = Field(default_factory=OutputContract)
    must_answer_topics: list[str] = Field(default_factory=list)
    must_refuse: list[str] = Field(default_factory=list)
    generation_notes: list[str] = Field(default_factory=list)


class EvalCase(BaseModel):
    case_id: str
    category: Literal["answerable", "refusal", "ambiguous", "cross_document"]
    question: str
    expected_sources: list[str] = Field(default_factory=list)
    key_facts: list[str] = Field(default_factory=list)
    should_refuse: bool = False
    rationale: str = ""


class EvalSuite(BaseModel):
    cases: list[EvalCase] = Field(default_factory=list)
    generation_summary: dict[str, Any] = Field(default_factory=dict)


class AgentOutput(BaseModel):
    answer: str
    citations: list[str] = Field(default_factory=list)
    refused: bool = False
    refusal_reason: str = ""
    tool_used: str = ""


class ToolCall(BaseModel):
    tool: str = "none"
    args: dict[str, Any] = Field(default_factory=dict)


class CaseResult(BaseModel):
    case_id: str
    category: str
    question: str
    passed: bool
    deterministic_score: float
    llm_score: float | None = None
    final_score: float
    grounded: bool
    fact_coverage: float
    refusal_correct: bool
    contract_valid: bool
    issues: list[str] = Field(default_factory=list)
    answer: str = ""
    citations: list[str] = Field(default_factory=list)
    retrieved_sources: list[str] = Field(default_factory=list)
    judge_notes: str = ""


class Scorecard(BaseModel):
    stage: str
    total_cases: int = 0
    passed_cases: int = 0
    overall_score: float = 0.0
    deterministic_score: float = 0.0
    llm_score: float | None = None
    metrics: dict[str, float] = Field(default_factory=dict)
    cases: list[CaseResult] = Field(default_factory=list)
    validation_note: str = ""


FailureCategory = Literal[
    "RETRIEVAL_MISS",
    "PROMPT_DEFECT",
    "HALLUCINATION",
    "WRONG_REFUSAL",
    "CONTRACT_VIOLATION",
    "UNKNOWN",
]


class FailureRecord(BaseModel):
    case_id: str
    category: FailureCategory
    evidence: str
    signals: dict[str, Any] = Field(default_factory=dict)
    llm_diagnosis: str = ""


class Change(BaseModel):
    kind: str
    target: str
    before: str
    after: str
    why: str
    addressed_case_ids: list[str] = Field(default_factory=list)


class IterationLog(BaseModel):
    iteration: int
    failures: list[FailureRecord] = Field(default_factory=list)
    changes: list[Change] = Field(default_factory=list)
    score_before: float = 0.0
    score_after: float = 0.0
    passed_before: int = 0
    passed_after: int = 0
    stop_reason: str = ""
    timestamp: str = Field(default_factory=utcnow)


class Manifest(BaseModel):
    run_id: str
    brief: str
    model: str
    base_url: str
    created_at: str = Field(default_factory=utcnow)
    documents: list[DocumentInfo] = Field(default_factory=list)
    status: str = "RUNNING"
    provider_stats: dict[str, Any] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)
    error: str = ""
