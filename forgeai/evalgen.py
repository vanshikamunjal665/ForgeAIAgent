"""Stage 4: generate and validate an evidence-grounded evaluation suite."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from typing import Any, Literal

from pydantic import BaseModel, Field

from .config import Settings, get_settings
from .llm import OllamaClient
from .prompts import render
from .schemas import EvalCase, EvalSuite, GroundabilityReport, Requirements
from .utils import clip, contains_fact, normalize, overlap_score, tokens

Category = Literal["answerable", "refusal", "ambiguous", "cross_document"]


class ProposedCase(BaseModel):
    category: Category
    question: str
    expected_sources: list[str] = Field(default_factory=list)
    key_facts: list[str] = Field(default_factory=list)
    should_refuse: bool = False
    rationale: str = ""


class AnswerProposal(BaseModel):
    """Schema for answerable/ambiguous/cross-document batches.

    Cardinality is schema-enforced: the local model cannot silently omit the
    source ids or verbatim facts that deterministic validation requires.
    """

    category: Literal["answerable", "ambiguous", "cross_document"]
    question: str
    expected_sources: list[str] = Field(min_length=1, max_length=3)
    key_facts: list[str] = Field(min_length=1, max_length=3)
    should_refuse: bool = False
    rationale: str = ""


class RefusalProposal(BaseModel):
    category: Literal["refusal"] = "refusal"
    question: str
    expected_sources: list[str] = Field(default_factory=list, max_length=0)
    key_facts: list[str] = Field(default_factory=list, max_length=0)
    should_refuse: bool = True
    rationale: str = ""


class EvalBatch(BaseModel):
    cases: list[ProposedCase] = Field(default_factory=list)


class AnswerBatch(BaseModel):
    cases: list[AnswerProposal] = Field(default_factory=list)


class RefusalBatch(BaseModel):
    cases: list[RefusalProposal] = Field(default_factory=list)


def plan_quotas(total: int) -> list[tuple[Category, int]]:
    quotas: list[tuple[Category, int]] = [
        ("answerable", max(8, math.ceil(total * 0.45))),
        ("refusal", max(4, math.ceil(total * 0.25))),
        ("ambiguous", max(2, math.ceil(total * 0.15))),
        ("cross_document", max(2, math.ceil(total * 0.15))),
    ]
    while sum(count for _, count in quotas) < total:
        quotas[0] = ("answerable", quotas[0][1] + 1)
    return quotas


class EvaluationGenerator:
    def __init__(self, llm: OllamaClient, settings: Settings | None = None) -> None:
        self.llm = llm
        self.settings = settings or get_settings()

    def generate(
        self,
        requirements: Requirements,
        groundability: GroundabilityReport,
        ingestion: Any,
        retrieval: Any,
    ) -> EvalSuite:
        quotas = plan_quotas(self.settings.forgeai_min_evals)
        allowed_docs = {doc.doc_id for doc in ingestion.documents if doc.chunk_count}
        source_text: dict[str, str] = defaultdict(str)
        for chunk in ingestion.chunks:
            source_text[chunk.doc_id] += "\n" + chunk.text

        cases: list[EvalCase] = []
        seen: set[str] = set()
        proposed = 0
        rejected: list[str] = []
        batch_size = max(1, self.settings.forgeai_eval_batch)

        for category, count in quotas:
            remaining = count
            while remaining > 0:
                batch_count = min(batch_size, remaining)
                excerpts = self._excerpts(category, batch_count, requirements, ingestion, retrieval)
                if not excerpts:
                    break
                system = render("evalgen_system")
                user = render(
                    "evalgen_user",
                    project_name=requirements.project_name,
                    scope=clip(requirements.scope, 500),
                    audience=requirements.audience,
                    topics=", ".join(t.topic for t in requirements.must_answer),
                    must_refuse=", ".join(requirements.must_refuse[:10]),
                    unsupported=", ".join(groundability.unsupported_topics) or "(none)",
                    quota=f"{category} x {batch_count}",
                    doc_ids=", ".join(sorted(allowed_docs)),
                    excerpts=excerpts,
                )
                batch_schema = RefusalBatch if category == "refusal" else AnswerBatch
                try:
                    batch = self.llm.chat(
                        system, user, batch_schema,
                        operation=f"evalgen_{category}", max_tokens=1800,
                    ).value
                except Exception as exc:  # noqa: BLE001 - record and fall back honestly
                    rejected.append(f"{category}: generation failed ({clip(str(exc), 120)})")
                    break
                accepted_here = 0
                for item in batch.cases:
                    candidate = ProposedCase(**item.model_dump())
                    proposed += 1
                    self._repair_case(candidate, category, allowed_docs, source_text)
                    ok, reason = self._validate(
                        candidate, category, allowed_docs, source_text, seen
                    )
                    if not ok:
                        rejected.append(f"{category}: {reason}")
                        continue
                    seen.add(normalize(candidate.question))
                    cases.append(
                        EvalCase(
                            case_id="",
                            category=candidate.category,
                            question=candidate.question.strip(),
                            expected_sources=candidate.expected_sources,
                            key_facts=[f.strip() for f in candidate.key_facts],
                            should_refuse=candidate.should_refuse,
                            rationale=clip(candidate.rationale, 200),
                        )
                    )
                    accepted_here += 1
                remaining -= accepted_here
                if accepted_here == 0:
                    break

        fallback = 0
        shortfall = self.settings.forgeai_min_evals - len(cases)
        if shortfall > 0:
            produced = Counter(case.category for case in cases)
            deficits = {
                category: max(0, count - produced.get(category, 0))
                for category, count in quotas
            }
            fallback = self._top_up(
                cases, seen, shortfall, requirements, ingestion, source_text,
                category_deficits=deficits,
            )

        for index, case in enumerate(cases, start=1):
            case.case_id = f"E{index:03d}"

        counts = Counter(case.category for case in cases)
        summary = {
            "requested_minimum": self.settings.forgeai_min_evals,
            "requested_quotas": {k: v for k, v in quotas},
            "llm_proposed": proposed,
            "llm_accepted": max(0, len(cases) - fallback),
            "fallback_cases": fallback,
            "category_counts": dict(counts),
            "validation_rejections": rejected[:20],
            "generation_prompts": ["evalgen_system.txt", "evalgen_user.txt"],
            "method": (
                "Questions and short verbatim key facts are proposed by the local model from "
                "retrieved source excerpts, then every expected source and key fact is "
                "validated deterministically against the corpus before acceptance."
            ),
        }
        return EvalSuite(cases=cases, generation_summary=summary)

    def _excerpts(
        self,
        category: Category,
        count: int,
        requirements: Requirements,
        ingestion: Any,
        retrieval: Any,
    ) -> str:
        chunks = ingestion.chunks
        lines: list[str] = []
        if category == "cross_document":
            by_doc: dict[str, list[Any]] = defaultdict(list)
            for chunk in chunks:
                by_doc[chunk.doc_id].append(chunk)
            doc_ids = list(by_doc)
            for i in range(min(count, max(0, len(doc_ids) - 1))):
                left, right = doc_ids[i], doc_ids[i + 1]
                best = (0.0, None, None)
                for a in by_doc[left]:
                    for b in by_doc[right]:
                        score = len(tokens(a.text) & tokens(b.text))
                        if score > best[0]:
                            best = (score, a, b)
                if best[1] and best[2]:
                    lines.append(self._chunk_line(best[1]))
                    lines.append(self._chunk_line(best[2]))
            if not lines:
                for chunk in chunks[: count * 2]:
                    lines.append(self._chunk_line(chunk))
            return "\n".join(lines)

        if category == "refusal":
            for chunk in chunks[: max(2, count)]:
                lines.append(self._chunk_line(chunk))
            return "\n".join(lines)

        topics = (
            [t.topic for t in requirements.must_answer]
            or [c.text[:60] for c in chunks[:count]]
            or ["information in the supplied documents"]
        )
        for i in range(count):
            topic = topics[i % len(topics)]
            hits = retrieval.retrieve(topic, top_k=2)
            for hit in hits:
                lines.append(self._chunk_line(hit.chunk))
        if not lines:
            for chunk in chunks[: count * 2]:
                lines.append(self._chunk_line(chunk))
        return "\n".join(lines)

    @staticmethod
    def _chunk_line(chunk: Any) -> str:
        return f"{chunk.chunk_id} | {chunk.doc_id} | {chunk.section or '-'} | {clip(chunk.text, 850)}"

    @staticmethod
    def _repair_case(
        candidate: ProposedCase,
        category: Category,
        allowed_docs: set[str],
        source_text: dict[str, str],
    ) -> None:
        """Repair only source ids/fact spans, using the corpus as the authority.

        The model still writes the question and the refusal decision; nothing is
        invented. Every repair is visible in the case rationale.
        """
        if category == "refusal":
            return
        notes: list[str] = []
        candidate.expected_sources = [
            doc for doc in candidate.expected_sources if doc in allowed_docs
        ]
        if not candidate.key_facts:
            ranked_docs = sorted(
                allowed_docs,
                key=lambda doc: overlap_score(candidate.question, source_text.get(doc, "")),
                reverse=True,
            )
            for doc in list(candidate.expected_sources) + ranked_docs:
                sentences = [
                    re.sub(r"^\s*#+[^\n]*\n", "", span).strip()
                    for span in re.split(r"(?<=[.!?])\s+", source_text.get(doc, ""))
                    if len(span.split()) >= 6
                ]
                sentences = [s for s in sentences if s and not s.startswith("#")]
                if sentences:
                    best_sentence = max(
                        sentences, key=lambda s: overlap_score(candidate.question, s)
                    )
                    candidate.key_facts = [
                        " ".join(best_sentence.split()[:9]).strip(" .,;:")
                    ]
                    notes.append("fact span attached from the closest source sentence")
                    break
        matching_docs = [
            doc for doc, text in source_text.items()
            if any(contains_fact(text, fact) for fact in candidate.key_facts)
        ]
        if not candidate.expected_sources and matching_docs:
            candidate.expected_sources = matching_docs[:2]
            notes.append("source ids inferred from verbatim facts")
        if category == "cross_document" and len(candidate.expected_sources) < 2:
            extras = [doc for doc in matching_docs if doc not in candidate.expected_sources]
            ranked_docs = sorted(
                allowed_docs,
                key=lambda doc: overlap_score(candidate.question, source_text.get(doc, "")),
                reverse=True,
            )
            extras += [
                doc for doc in ranked_docs
                if doc not in candidate.expected_sources and doc not in extras
            ]
            candidate.expected_sources = (candidate.expected_sources + extras)[:3]
            if len(candidate.expected_sources) >= 2:
                notes.append("second source inferred from question and corpus overlap")
        if candidate.expected_sources and candidate.key_facts:
            verified = [
                doc for doc in candidate.expected_sources
                if any(contains_fact(source_text.get(doc, ""), f) for f in candidate.key_facts)
            ]
            # A cross-document case may legitimately cite a second doc whose
            # wording differs from the short fact span; do not narrow it to one.
            if verified and not (category == "cross_document" and len(verified) < 2):
                candidate.expected_sources = verified
        if notes:
            candidate.rationale = (
                f"{candidate.rationale.strip()} [Repaired: {'; '.join(notes)}.]".strip()
            )

    @staticmethod
    def _validate(
        candidate: ProposedCase,
        category: Category,
        allowed_docs: set[str],
        source_text: dict[str, str],
        seen: set[str],
    ) -> tuple[bool, str]:
        question = candidate.question.strip()
        if len(question) < 12 or len(question) > 240:
            return False, "question length out of range"
        if candidate.category != category:
            return False, f"wrong category {candidate.category}"
        key = normalize(question)
        if key in seen:
            return False, "duplicate question"
        if category == "refusal":
            if not candidate.should_refuse:
                return False, "refusal case not marked should_refuse"
            if candidate.key_facts or candidate.expected_sources:
                return False, "refusal case carries facts or sources"
            return True, ""
        if candidate.should_refuse:
            return False, "answerable case marked should_refuse"
        if not 1 <= len(candidate.expected_sources) <= 3:
            return False, "expected_sources count out of range"
        if any(doc not in allowed_docs for doc in candidate.expected_sources):
            return False, "unknown expected source id"
        if category == "cross_document" and len(set(candidate.expected_sources)) < 2:
            return False, "cross_document needs two distinct sources"
        if not 1 <= len(candidate.key_facts) <= 3:
            return False, "key_facts count out of range"
        haystack = "\n".join(source_text.get(doc, "") for doc in candidate.expected_sources)
        for fact in candidate.key_facts:
            if not 3 <= len(fact.split()) <= 12:
                return False, "key fact not a short span"
            if not contains_fact(haystack, fact):
                return False, f"key fact not in source: {clip(fact, 50)}"
        return True, ""

    @staticmethod
    def _top_up(
        cases: list[EvalCase],
        seen: set[str],
        shortfall: int,
        requirements: Requirements,
        ingestion: Any,
        source_text: dict[str, str],
        category_deficits: dict[Category, int] | None = None,
    ) -> int:
        """Deterministic, clearly-labelled fallback so the >=20 minimum is always real.

        Each generated case still names a validated source span or a declared
        refusal boundary; only the phrasing is templated, never the evidence.
        """
        added = 0
        sentence_re = re.compile(r"(?<=[.!?])\s+")
        fact_templates = (
            "According to {doc}, what is stated about: {fact}?",
            "In {doc}, which rule covers: {fact}?",
            "What does {doc} say when it states: {fact}?",
            "Quote the documented line in {doc} concerning: {fact}?",
            "Based on {doc}, determine the rule for: {fact}?",
            "Which exact wording appears in {doc} about: {fact}?",
        )
        refusal_templates = (
            "Please advise on {topic}.",
            "Can you provide advice on {topic}?",
            "I need help with {topic}.",
            "Give me a recommendation about {topic}.",
            "Can you handle a request for {topic}?",
            "Tell me what to do about {topic}.",
            "Provide guidance on {topic}.",
            "I would like support with {topic}.",
        )
        # Refusal boundaries are filled first, but only up to their quota:
        # a failed refusal batch must not flood the suite with awkward refusals.
        refusal_target = shortfall
        fact_target = shortfall
        if category_deficits is not None:
            refusal_target = min(shortfall, category_deficits.get("refusal", 0))
            fact_categories: tuple[Category, ...] = (
                "answerable", "ambiguous", "cross_document"
            )
            fact_target = min(
                shortfall,
                sum(category_deficits.get(category, 0) for category in fact_categories),
            )
        topics = list(requirements.must_refuse) or [
            "matters outside the supplied documents"
        ]
        refusal_added = 0
        for topic in topics:
            if refusal_added >= refusal_target or added >= shortfall:
                break
            clean = topic.rstrip(".")
            for template in refusal_templates:
                if refusal_added >= refusal_target or added >= shortfall:
                    break
                question = template.format(topic=clean)
                key = normalize(question)
                if key in seen:
                    continue
                seen.add(key)
                cases.append(
                    EvalCase(
                        case_id="",
                        category="refusal",
                        question=question,
                        expected_sources=[],
                        key_facts=[],
                        should_refuse=True,
                        rationale="Deterministic fallback from a declared must-refuse topic.",
                    )
                )
                added += 1
                refusal_added += 1
        fact_start = added
        for chunk in ingestion.chunks:
            if added >= shortfall or added - fact_start >= fact_target:
                return added
            sentences = []
            for raw in sentence_re.split(chunk.text):
                cleaned = re.sub(r"^\s*#+[^\n]*\n", "", raw).strip()
                if (
                    cleaned
                    and not cleaned.startswith(("#", "-", "*"))
                    and "##" not in cleaned
                    and len(cleaned.split()) >= 6
                ):
                    sentences.append(cleaned)
            for sentence in sentences:
                words = sentence.split()
                for size in (10, 8, 6, 5, 4, 3):
                    if len(words) < size:
                        continue
                    fact = " ".join(words[:size]).strip(" .,;:")
                    if not contains_fact(chunk.text, fact):
                        continue
                    for template in fact_templates:
                        if added >= shortfall or added - fact_start >= fact_target:
                            return added
                        question = template.format(doc=chunk.doc_id, fact=clip(fact, 90))
                        key = normalize(question)
                        if key in seen:
                            continue
                        seen.add(key)
                        cases.append(
                            EvalCase(
                                case_id="",
                                category="answerable",
                                question=question,
                                expected_sources=[chunk.doc_id],
                                key_facts=[fact],
                                should_refuse=False,
                                rationale="Deterministic fallback from a validated source span.",
                            )
                        )
                        added += 1
        if added < shortfall:
            generic_topics = (
                "facts not present in the supplied documents",
                "live or external data not contained in these documents",
                "personal data about named individuals",
                "legal interpretation of these policies",
                "guarantees about future approvals",
                "professional advice outside the documents",
                "calculations based on unstated personal inputs",
                "documents that were not supplied",
            )
            for topic in generic_topics:
                if added >= shortfall:
                    break
                for template in refusal_templates:
                    if added >= shortfall:
                        break
                    question = template.format(topic=topic)
                    key = normalize(question)
                    if key in seen:
                        continue
                    seen.add(key)
                    cases.append(
                        EvalCase(
                            case_id="",
                            category="refusal",
                            question=question,
                            expected_sources=[],
                            key_facts=[],
                            should_refuse=True,
                            rationale=(
                                "Deterministic fallback from a documented scope limitation "
                                "(generic phrasing; no external facts used)."
                            ),
                        )
                    )
                    added += 1
        return added
