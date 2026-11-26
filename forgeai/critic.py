"""Stage 6: per-failure classification and targeted, bounded repairs."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel

from .config import Settings, get_settings
from .llm import OllamaClient
from .prompts import render
from .runner import GeneratedAgent
from .schemas import (
    CaseResult,
    Change,
    EvalSuite,
    FailureCategory,
    FailureRecord,
    IterationLog,
    Scorecard,
)
from .utils import clip, write_json


class Diagnosis(BaseModel):
    case_id: str
    category: FailureCategory
    reason: str = ""
    suggested_fix: str = ""


class CriticBatch(BaseModel):
    diagnoses: list[Diagnosis] = []


def classify_failure(case: CaseResult, expected_sources: list[str]) -> tuple[FailureCategory, str, dict[str, Any]]:
    """Deterministic primary classifier; LLM diagnosis is advisory only."""
    signals = {
        "retrieved_sources": case.retrieved_sources,
        "expected_sources": expected_sources,
        "grounded": case.grounded,
        "fact_coverage": case.fact_coverage,
        "refusal_correct": case.refusal_correct,
        "contract_valid": case.contract_valid,
        "issues": case.issues,
    }
    if not case.refusal_correct:
        return "WRONG_REFUSAL", "Refused an in-scope question or answered an out-of-scope one.", signals
    if not case.contract_valid:
        return "CONTRACT_VIOLATION", "Output shape, citations or word budget violated the contract.", signals
    if expected_sources and not set(expected_sources) & set(case.retrieved_sources):
        return "RETRIEVAL_MISS", "Expected source document was absent from retrieved context.", signals
    if not case.grounded:
        return "HALLUCINATION", "Answer contains claims not supported by retrieved evidence.", signals
    if case.fact_coverage < 0.99:
        return "PROMPT_DEFECT", "Expected facts were available but not fully expressed.", signals
    return "UNKNOWN", "Case failed without a dominant deterministic signal.", signals


class Optimizer:
    def __init__(self, llm: OllamaClient, settings: Settings | None = None) -> None:
        self.llm = llm
        self.settings = settings or get_settings()

    def optimise(
        self,
        agent: GeneratedAgent,
        suite: EvalSuite,
        initial: Scorecard,
        judge: Any,
        run_dir: Any,
    ) -> tuple[Scorecard, list[IterationLog]]:
        current = initial
        logs: list[IterationLog] = []
        cases_by_id = {case.case_id: case for case in suite.cases}
        strategy = "broad"

        for iteration in range(1, self.settings.forgeai_max_iterations + 1):
            # The first pass improves both outright failures and cases below
            # the quality target. If that patch is reverted, a second pass tries
            # a narrower, example-anchored repair on the outright failures only.
            failures = [
                case for case in current.cases
                if not case.passed
                or (
                    strategy == "broad"
                    and case.final_score < self.settings.forgeai_target_score
                )
            ]
            if not failures:
                break
            snapshot = agent.definition.model_copy(deep=True)
            records = []
            for failure in failures:
                category, evidence, signals = classify_failure(
                    failure, cases_by_id[failure.case_id].expected_sources
                )
                records.append(
                    FailureRecord(
                        case_id=failure.case_id,
                        category=category,
                        evidence=evidence,
                        signals=signals,
                    )
                )
            self._attach_llm_diagnoses(records, failures, cases_by_id)
            changes = self._apply_patches(
                agent, records, cases_by_id, iteration, strategy=strategy
            )

            log = IterationLog(
                iteration=iteration,
                failures=records,
                changes=changes,
                score_before=current.overall_score,
                score_after=current.overall_score,
                passed_before=current.passed_cases,
                passed_after=current.passed_cases,
            )
            if not changes:
                log.stop_reason = "No patchable failure category found"
                logs.append(log)
                write_json(run_dir / "iteration_logs" / f"iteration_{iteration}.json", log.model_dump(mode="json"))
                break

            new_score = judge.judge_suite(agent, suite, stage=f"iteration_{iteration}")
            write_json(
                run_dir / "scorecards" / f"iteration_{iteration}.json",
                new_score.model_dump(mode="json"),
            )
            log.score_after = new_score.overall_score
            log.passed_after = new_score.passed_cases
            if new_score.overall_score <= current.overall_score:
                agent.definition = snapshot
                retry_conservative = (
                    strategy == "broad" and iteration < self.settings.forgeai_max_iterations
                )
                if retry_conservative:
                    log.stop_reason = "No score improvement; patch reverted; trying conservative strategy"
                    strategy = "conservative"
                else:
                    log.stop_reason = "No score improvement; patch reverted"
                logs.append(log)
                write_json(run_dir / "iteration_logs" / f"iteration_{iteration}.json", log.model_dump(mode="json"))
                if not retry_conservative:
                    break
                continue
            current = new_score
            if current.overall_score >= self.settings.forgeai_target_score:
                log.stop_reason = "Target score reached"
            elif iteration == self.settings.forgeai_max_iterations:
                log.stop_reason = "Iteration budget exhausted"
            logs.append(log)
            write_json(run_dir / "iteration_logs" / f"iteration_{iteration}.json", log.model_dump(mode="json"))
            if log.stop_reason:
                break
        return current, logs

    def _attach_llm_diagnoses(
        self,
        records: list[FailureRecord],
        failures: list[CaseResult],
        cases_by_id: dict[str, Any],
    ) -> None:
        lines = []
        for record, failure in zip(records, failures):
            lines.append(
                f"{record.case_id} | {record.category} | {json.dumps(record.signals, default=str)} | "
                f"{clip(failure.question, 180)} | {clip(failure.answer, 300)} | "
                f"{json.dumps(cases_by_id[failure.case_id].key_facts, ensure_ascii=False)}"
            )
        try:
            batch = self.llm.chat(
                render("critic_system"),
                render("critic_user", cases="\n".join(lines[:12])),
                CriticBatch,
                operation="critic_diagnosis",
                max_tokens=1600,
            ).value
        except Exception:  # noqa: BLE001 - diagnosis is advisory; never fail a run over it
            return
        for diagnosis in batch.diagnoses:
            for record in records:
                if record.case_id == diagnosis.case_id:
                    record.llm_diagnosis = clip(diagnosis.suggested_fix, 200)
                    break

    def _apply_patches(
        self,
        agent: GeneratedAgent,
        records: list[FailureRecord],
        cases_by_id: dict[str, Any],
        iteration: int,
        strategy: str = "broad",
    ) -> list[Change]:
        by_category: dict[str, list[FailureRecord]] = {}
        for record in records:
            by_category.setdefault(record.category, []).append(record)
        changes: list[Change] = []
        definition = agent.definition
        prompt_before = definition.system_prompt

        if "RETRIEVAL_MISS" in by_category:
            ids = [r.case_id for r in by_category["RETRIEVAL_MISS"]]
            old_top = definition.retrieval_config.top_k
            old_threshold = definition.retrieval_config.threshold
            definition.retrieval_config.top_k = min(12, old_top + 2)
            definition.retrieval_config.threshold = max(0.0, round(old_threshold - 0.02, 3))
            changes.append(
                Change(
                    kind="retrieval_config",
                    target="top_k, threshold",
                    before=f"top_k={old_top}, threshold={old_threshold}",
                    after=f"top_k={definition.retrieval_config.top_k}, threshold={definition.retrieval_config.threshold}",
                    why="Expected source documents were missing from retrieved context.",
                    addressed_case_ids=ids,
                )
            )

        instructions: list[str] = []
        instruction_ids: list[str] = []
        for category, group in by_category.items():
            ids = [r.case_id for r in group]
            instruction_ids.extend(ids)
            if category in ("PROMPT_DEFECT", "CONTRACT_VIOLATION"):
                instructions.append(
                    f"[Fix {iteration}] For each answerable question, state the exact documented rule "
                    "in one or two sentences and include a valid doc_id#chunk_id citation."
                )
            elif category == "HALLUCINATION":
                if strategy == "conservative":
                    examples = [
                        cases_by_id[case_id].question[:90]
                        for case_id in ids[:2]
                        if case_id in cases_by_id
                    ]
                    focus = "; ".join(examples) or "the flagged questions"
                    instructions.append(
                        f"[Fix {iteration}] For {focus}, begin with the exact evidence sentence "
                        "containing the answer and cite it; keep any remaining sentences short "
                        "and strictly tied to cited evidence."
                    )
                else:
                    instructions.append(
                        f"[Fix {iteration}] Never state a fact that is absent from the retrieved evidence; "
                        "if it is absent, use the exact refusal phrase."
                    )
            elif category == "WRONG_REFUSAL":
                if strategy == "conservative":
                    phrase = definition.output_contract.refusal_phrase
                    instructions.append(
                        f"[Fix {iteration}] For the flagged out-of-scope questions, reply exactly "
                        f"'{phrase}' and add nothing else."
                    )
                else:
                    topics = [
                        cases_by_id[case_id].question[:80] for case_id in ids[:2] if case_id in cases_by_id
                    ]
                    topics_text = "; ".join(topics) or "documented topics"
                    instructions.append(
                        f"[Fix {iteration}] Answer questions within the documented scope, including: {topics_text}. "
                        "Refuse only documented exclusions and unsupported topics."
                    )
            elif category == "UNKNOWN":
                instructions.append(
                    f"[Fix {iteration}] For the flagged questions, quote the exact documented rule "
                    "in one or two sentences and attach a valid doc_id#chunk_id citation."
                )

        if instructions:
            addition = "\n" + "\n".join(dict.fromkeys(instructions))[:900]
            definition.system_prompt = (definition.system_prompt + addition).strip()
            changes.append(
                Change(
                    kind="system_prompt",
                    target="system_prompt",
                    before=clip(prompt_before, 240),
                    after=clip(definition.system_prompt[-400:], 240),
                    why="Targeted instruction derived from classified failures; no full regeneration.",
                    addressed_case_ids=list(dict.fromkeys(instruction_ids)),
                )
            )
        return changes
