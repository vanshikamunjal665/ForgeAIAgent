"""Stage 2: groundability guard. Unsupported topics become explicit refusals."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from .config import Settings, get_settings
from .llm import OllamaClient
from .prompts import render
from .schemas import EvidenceItem, Gap, GroundabilityReport, Requirements
from .utils import clip, overlap_score

SUPPORTED_SCORE = 0.10
BORDERLINE_LOW = 0.025
BORDERLINE_HIGH = 0.18


class VerdictItem(BaseModel):
    topic: str
    supported: bool
    reason: str = ""
    evidence_chunk_id: str = ""


class GroundabilityVerdict(BaseModel):
    items: list[VerdictItem] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class GroundabilityGuard:
    """Deterministic retrieval evidence first; the model may only *reduce* confidence."""

    def __init__(self, llm: OllamaClient, settings: Settings | None = None) -> None:
        self.llm = llm
        self.settings = settings or get_settings()

    def analyse(
        self,
        brief: str,
        requirements: Requirements,
        retrieval: Any,
    ) -> GroundabilityReport:
        matrix: list[EvidenceItem] = []
        for topic in requirements.must_answer:
            query = f"{topic.topic}. {topic.detail}".strip()
            hits = retrieval.retrieve(query, top_k=3)
            best = hits[0] if hits else None
            score = float(best.score) if best else 0.0
            # A topic is supported if ANY of the top hits contains a concrete
            # lexical match. Looking only at rank 1 can miss a CSV catalogue
            # behind an unrelated policy heading.
            supported_hits = [
                hit for hit in hits
                if hit.score >= SUPPORTED_SCORE or overlap_score(query, hit.chunk.text) >= 0.30
            ]
            supported = bool(supported_hits)
            evidence = (
                max(supported_hits, key=lambda hit: overlap_score(query, hit.chunk.text))
                if supported_hits else best
            )
            excerpt = clip(evidence.chunk.text, 420) if evidence else ""
            matrix.append(
                EvidenceItem(
                    topic=topic.topic,
                    supported=supported,
                    best_chunk_id=evidence.chunk.chunk_id if evidence else "",
                    best_doc_id=evidence.chunk.doc_id if evidence else "",
                    score=round(score, 4),
                    excerpt=excerpt,
                    note=(
                        "deterministic evidence"
                        if supported
                        else "no reliable evidence in the supplied documents"
                    ),
                )
            )

        borderline = [
            item for item in matrix
            if not item.supported and BORDERLINE_LOW <= item.score <= BORDERLINE_HIGH
        ]
        notes: list[str] = []
        if borderline:
            rows = "\n".join(
                f"{item.topic} | score={item.score:.3f} | chunk={item.best_chunk_id} | "
                f"excerpt={item.excerpt}"
                for item in borderline
            )
            system = render("groundability_system")
            user = render(
                "groundability_user",
                brief=brief,
                matrix=rows,
                scope=requirements.scope,
                must_refuse=", ".join(requirements.must_refuse),
            )
            try:
                verdict = self.llm.chat(
                    system, user, GroundabilityVerdict,
                    operation="groundability", max_tokens=1200,
                ).value
                known = {item.topic: item for item in matrix}
                for decided in verdict.items:
                    item = known.get(decided.topic)
                    if item is None:
                        continue
                    if decided.supported and decided.evidence_chunk_id == item.best_chunk_id and item.excerpt:
                        item.supported = True
                        item.note = f"model-confirmed: {clip(decided.reason, 160)}"
                    elif not decided.supported:
                        item.supported = False
                        item.note = f"model-rejected: {clip(decided.reason, 160)}"
                notes.extend(clip(n, 240) for n in verdict.notes[:3])
            except Exception as exc:  # noqa: BLE001 - deterministic guard must always return
                notes.append(f"Model adjudication unavailable ({exc}); deterministic evidence used.")

        unsupported = [item.topic for item in matrix if not item.supported]
        status: Literal["SUPPORTED", "PARTIAL", "BLOCKED"]
        if len(unsupported) > len(matrix) / 2 and matrix:
            status = "BLOCKED"
        elif unsupported:
            status = "PARTIAL"
        else:
            status = "SUPPORTED"
        notes.append(
            f"{len(matrix) - len(unsupported)}/{len(matrix)} required topics have document evidence."
        )

        report = GroundabilityReport(
            status=status,
            evidence_matrix=matrix,
            unsupported_topics=unsupported,
            notes=notes,
        )
        self._apply_to_requirements(requirements, report, brief)
        return report

    @staticmethod
    def _apply_to_requirements(
        requirements: Requirements, report: GroundabilityReport, brief: str
    ) -> None:
        """Convert unsupported asks into refusal boundaries — never hallucinate them."""
        existing = {g.topic for g in requirements.gaps}
        for topic in report.unsupported_topics:
            if topic not in existing:
                requirements.gaps.append(
                    Gap(
                        topic=topic,
                        reason="The supplied documents do not contain evidence for this brief topic.",
                        severity="partial",
                        resolution="Refuse explicitly with the declared refusal phrase; do not infer.",
                    )
                )
                requirements.must_refuse.append(
                    f"Questions about {topic} (not supported by the supplied documents)"
                )
        if report.status == "BLOCKED":
            requirements.limitations.append(
                "Majority of required topics are unsupported; the agent must refuse most asks."
            )
            requirements.limitations.append(
                f"Brief under review: {clip(brief, 200)}"
            )
