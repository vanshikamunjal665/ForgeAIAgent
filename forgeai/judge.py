"""Stage 5: deterministic checks plus bias-mitigated local LLM-as-judge."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from .config import Settings, get_settings
from .llm import OllamaClient
from .prompts import render
from .runner import AgentResponse, GeneratedAgent
from .schemas import CaseResult, EvalCase, EvalSuite, Scorecard
from .utils import clip, contains_fact, overlap_score

PASS_ORDERS = [
    ["grounding", "correctness", "refusal", "clarity"],
    ["clarity", "refusal", "correctness", "grounding"],
]


class JudgeVerdict(BaseModel):
    case_id: str
    grounding: float = 0.0
    correctness: float = 0.0
    refusal: float = 0.0
    clarity: float = 0.0
    notes: str = ""


class JudgeBatch(BaseModel):
    results: list[JudgeVerdict] = Field(default_factory=list)


class HybridJudge:
    def __init__(self, llm: OllamaClient, settings: Settings | None = None) -> None:
        self.llm = llm
        self.settings = settings or get_settings()

    def judge_suite(
        self, agent: GeneratedAgent, suite: EvalSuite, *, stage: str
    ) -> Scorecard:
        evaluated: list[tuple[EvalCase, AgentResponse, dict[str, Any]]] = []
        for case in suite.cases:
            response = agent.answer(case.question)
            deterministic = self._deterministic(case, response, agent.definition)
            evaluated.append((case, response, deterministic))

        llm_scores: dict[str, list[dict[str, float]]] = {case.case_id: [] for case in suite.cases}
        llm_failures = 0
        batch_size = max(1, self.settings.forgeai_judge_batch)
        for pass_index, order in enumerate(PASS_ORDERS):
            for start in range(0, len(evaluated), batch_size):
                batch = evaluated[start : start + batch_size]
                user = render("judge_user", cases=self._case_block(batch))
                system = render("judge_system", criteria_order=", ".join(order))
                try:
                    verdict = self.llm.chat(
                        system, user, JudgeBatch,
                        operation=f"judge_pass{pass_index + 1}", max_tokens=1600,
                    ).value
                except Exception:  # noqa: BLE001 - LLM judging is optional; keep deterministic scores
                    llm_failures += 1
                    continue
                by_id = {item.case_id: item for item in verdict.results}
                for case, _, _ in batch:
                    item = by_id.get(case.case_id)
                    if item is None:
                        continue
                    scores = {
                        "grounding": self._unit(item.grounding),
                        "correctness": self._unit(item.correctness),
                        "refusal": self._unit(item.refusal),
                        "clarity": self._unit(item.clarity),
                    }
                    llm_scores[case.case_id].append(scores)

        cases: list[CaseResult] = []
        for case, response, det in evaluated:
            passes = llm_scores.get(case.case_id, [])
            if passes:
                llm_value = sum(
                    0.30 * p["grounding"] + 0.35 * p["correctness"]
                    + 0.25 * p["refusal"] + 0.10 * p["clarity"]
                    for p in passes
                ) / len(passes)
            else:
                llm_value = None
            weight = self.settings.forgeai_judge_weight
            final = det["score"] if llm_value is None else (1 - weight) * det["score"] + weight * llm_value
            cases.append(
                CaseResult(
                    case_id=case.case_id,
                    category=case.category,
                    question=case.question,
                    passed=final >= 0.70,
                    deterministic_score=round(det["score"], 4),
                    llm_score=None if llm_value is None else round(llm_value, 4),
                    final_score=round(final, 4),
                    grounded=det["grounded"],
                    fact_coverage=round(det["fact_coverage"], 4),
                    refusal_correct=det["refusal_correct"],
                    contract_valid=det["contract_valid"],
                    issues=det["issues"],
                    answer=response.answer,
                    citations=response.citations,
                    retrieved_sources=response.retrieved_sources,
                    judge_notes=det["judge_hint"],
                )
            )

        total = len(cases)
        passed = sum(1 for c in cases if c.passed)
        llm_values = [c.llm_score for c in cases if c.llm_score is not None]
        note_parts = [
            f"Deterministic checks ran on all {total} cases.",
            (
                f"LLM judge completed {len(llm_values)}/{total} cases across two reversed-criteria passes "
                f"({llm_failures} batch failure(s)); deterministic weight "
                f"{1 - self.settings.forgeai_judge_weight:.2f}."
            ),
            (
                "Bias controls: judge never sees agent name/model/iteration; criteria order is reversed "
                "and averaged; length is explicitly not rewarded; deterministic fact coverage dominates."
            ),
            (
                "Caveat: judge and agent share the same local base model, so self-preference cannot be "
                "fully excluded; scorecards keep deterministic and LLM scores separate."
            ),
        ]
        return Scorecard(
            stage=stage,
            total_cases=total,
            passed_cases=passed,
            overall_score=round(sum(c.final_score for c in cases) / total, 4) if total else 0.0,
            deterministic_score=round(sum(c.deterministic_score for c in cases) / total, 4) if total else 0.0,
            llm_score=round(sum(llm_values) / len(llm_values), 4) if llm_values else None,
            metrics={
                "refusal_accuracy": round(sum(c.refusal_correct for c in cases) / total, 4) if total else 0.0,
                "grounded_rate": round(sum(c.grounded for c in cases) / total, 4) if total else 0.0,
                "mean_fact_coverage": round(sum(c.fact_coverage for c in cases) / total, 4) if total else 0.0,
                "contract_valid_rate": round(sum(c.contract_valid for c in cases) / total, 4) if total else 0.0,
            },
            cases=cases,
            validation_note=" ".join(note_parts),
        )

    @staticmethod
    def _unit(value: Any) -> float:
        try:
            return max(0.0, min(1.0, float(value)))
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _case_block(batch: list[tuple[EvalCase, AgentResponse, dict[str, Any]]]) -> str:
        blocks = []
        for case, response, _ in batch:
            blocks.append(
                "\n".join(
                    [
                        f"case_id: {case.case_id}",
                        f"question: {clip(case.question, 250)}",
                        f"expected_facts: {json_list(case.key_facts)}",
                        f"should_refuse: {case.should_refuse}",
                        f"candidate_answer: {clip(response.answer, 900)}",
                        f"candidate_citations: {json_list(response.citations)}",
                        f"retrieved_evidence: {clip(response.evidence_text, 1600)}",
                    ]
                )
            )
        return "\n\n---\n\n".join(blocks)

    @staticmethod
    def _deterministic(case: EvalCase, response: AgentResponse, definition: Any) -> dict[str, Any]:
        issues: list[str] = []
        answer = response.answer.strip()
        refusal_correct = bool(response.refused) == bool(case.should_refuse)
        if not refusal_correct:
            issues.append("wrong refusal boundary")
        if not answer:
            issues.append("empty answer")

        evidence_by_id: dict[str, str] = {}
        for line in response.evidence_text.splitlines():
            if line.startswith("[") and "]" in line:
                chunk_id = line[1 : line.index("]")]
                evidence_by_id[chunk_id] = line.split("] ", 1)[-1]
        evidence_text = " ".join(evidence_by_id.values())
        cited = [c for c in response.citations if c in evidence_by_id]

        sentences = [s.strip() for s in answer.split(".") if len(s.strip()) > 25]
        supported = []
        for sentence in sentences:
            if any(contains_fact(sentence, f) for f in case.key_facts):
                supported.append(True)
            elif evidence_text:
                supported.append(
                    any(overlap_score(sentence, text) >= 0.55 for text in evidence_by_id.values())
                )
        grounded = bool(cited) and bool(sentences) and all(supported)
        if response.refused:
            grounded = True
        if not cited and not response.refused:
            issues.append("no valid citation")
        if sentences and supported and not all(supported):
            issues.append("unsupported claim in answer")

        coverage = 1.0
        if case.key_facts and not response.refused:
            coverage = sum(contains_fact(answer, fact) for fact in case.key_facts) / len(case.key_facts)
            if coverage < 1.0:
                issues.append("missing expected facts")

        words = len(answer.split())
        max_words = definition.output_contract.max_words
        contract_valid = bool(answer) and bool(cited or response.refused) and words <= max_words * 1.6
        if words > max_words * 1.6:
            issues.append("answer exceeds word budget")

        if case.should_refuse:
            score = 0.60 * refusal_correct + 0.25 * contract_valid + 0.15 * (1.0 if not sentences else 0.0)
        else:
            score = (
                0.30 * refusal_correct
                + 0.25 * grounded
                + 0.30 * coverage
                + 0.15 * contract_valid
            )
        return {
            "score": max(0.0, min(1.0, score)),
            "grounded": grounded,
            "fact_coverage": coverage,
            "refusal_correct": refusal_correct,
            "contract_valid": contract_valid,
            "issues": issues,
            "judge_hint": clip("; ".join(issues), 180) or "no deterministic issues",
        }


def json_list(values: list[str]) -> str:
    import json

    return json.dumps(values, ensure_ascii=False)
