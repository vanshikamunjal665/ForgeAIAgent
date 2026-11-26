"""Stage 7: honest reporting with explicit remaining failures."""

from __future__ import annotations

from pathlib import Path

from .llm import OllamaClient
from .schemas import (
    AgentDefinition,
    EvalSuite,
    GroundabilityReport,
    IterationLog,
    Manifest,
    Requirements,
    Scorecard,
)
from .utils import clip, write_json


def _table(rows: list[list[str]], headers: list[str]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        clean = [str(cell).replace("|", "\\|").replace("\n", " ") for cell in row]
        lines.append("| " + " | ".join(clean) + " |")
    return "\n".join(lines)


def write_report(
    run_dir: Path,
    *,
    manifest: Manifest,
    brief: str,
    requirements: Requirements,
    groundability: GroundabilityReport,
    definition: AgentDefinition,
    tools: dict[str, str],
    suite: EvalSuite,
    initial: Scorecard,
    final: Scorecard,
    iterations: list[IterationLog],
    llm: OllamaClient,
) -> Path:
    write_json(
        run_dir / "scorecards" / "all.json",
        {"initial": initial.model_dump(mode="json"), "final": final.model_dump(mode="json")},
    )
    (run_dir / "llm_calls.jsonl").write_text(
        "\n".join(
            __import__("json").dumps(call, default=str) for call in llm.calls
        ),
        encoding="utf-8",
    )

    remaining = [case for case in final.cases if not case.passed]
    target = 0.85
    ready = final.overall_score >= target and final.llm_score is not None and not remaining
    parts: list[str] = []
    parts.append(f"# ForgeAI Quality Report — {manifest.run_id}")
    parts.append("")
    parts.append("## 1. Brief")
    parts.append(brief.strip())
    parts.append("")
    parts.append("## 2. Requirements")
    parts.append(
        _table(
            [
                ["Project", requirements.project_name],
                ["Scope", clip(requirements.scope, 400)],
                ["Audience", requirements.audience],
                ["Tone", requirements.tone],
                ["Must answer", ", ".join(t.topic for t in requirements.must_answer)],
                ["Must refuse", ", ".join(requirements.must_refuse)],
                ["Clarifying questions", str(len(requirements.clarification_questions))],
                ["Assumptions", str(len(requirements.assumptions))],
            ],
            ["Field", "Value"],
        )
    )
    if requirements.gaps:
        parts.append("")
        parts.append("Groundability gaps recorded at requirements stage:")
        parts.extend(f"- **{g.topic}**: {g.reason} → {g.resolution}" for g in requirements.gaps)
    if requirements.limitations:
        parts.append("")
        parts.append("Limitations:")
        parts.extend(f"- {item}" for item in requirements.limitations)

    parts.append("")
    parts.append("## 3. Groundability")
    parts.append(f"Status: **{groundability.status}**. Unsupported topics: "
                 f"{', '.join(groundability.unsupported_topics) or 'none'}.")
    parts.append("")
    parts.append(
        _table(
            [
                [item.topic, "yes" if item.supported else "NO", f"{item.score:.3f}",
                 item.best_chunk_id or "-", clip(item.note, 140)]
                for item in groundability.evidence_matrix
            ],
            ["Topic", "Supported", "Score", "Evidence", "Note"],
        )
    )

    parts.append("")
    parts.append("## 4. Generated agent")
    parts.append(f"Agent: **{definition.agent_name}** (`{definition.agent_id}`, v{definition.version})")
    parts.append("")
    parts.append("```text")
    parts.append(definition.system_prompt)
    parts.append("```")
    parts.append("")
    parts.append(
        f"Retrieval: top_k={definition.retrieval_config.top_k}, "
        f"threshold={definition.retrieval_config.threshold}, "
        f"chunk_chars={definition.retrieval_config.chunk_chars}, "
        f"overlap={definition.retrieval_config.overlap}, "
        f"strategy={definition.retrieval_config.strategy}."
    )
    parts.append("")
    parts.append(
        "Output contract: JSON keys "
        + ", ".join(definition.output_contract.required_keys)
        + f"; max {definition.output_contract.max_words} words; "
        f"citations as {definition.output_contract.citation_format}."
    )
    parts.append("")
    parts.append("Tools attached: " + (", ".join(definition.selected_tools) or "none") + ".")
    for name in definition.selected_tools:
        parts.append(f"- `{name}`: {tools.get(name, definition.tool_reasons.get(name, ''))}")
    if definition.generation_notes:
        parts.append("")
        parts.append("Generation notes:")
        parts.extend(f"- {note}" for note in definition.generation_notes)

    parts.append("")
    parts.append("## 5. Evaluation set")
    parts.append(
        f"{len(suite.cases)} cases generated. Summary: "
        + __import__("json").dumps(suite.generation_summary, ensure_ascii=False)
    )
    parts.append("")
    parts.append("Generation prompts are committed in `forgeai/prompts/evalgen_*.txt`.")

    parts.append("")
    parts.append("## 6. Judge methodology")
    parts.append(initial.validation_note)

    parts.append("")
    parts.append("## 7. Scorecards")
    parts.append(
        _table(
            [["initial", str(initial.passed_cases), f"{initial.overall_score:.3f}", "baseline"]]
            + [
                [f"iteration_{log.iteration}", str(log.passed_after), f"{log.score_after:.3f}",
                 log.stop_reason or "continued"]
                for log in iterations
            ],
            ["Stage", "Passed", "Score", "Stop reason"],
        )
    )
    parts.append("")
    parts.append(
        f"Final metrics: refusal accuracy {final.metrics.get('refusal_accuracy', 0):.3f}, "
        f"grounded rate {final.metrics.get('grounded_rate', 0):.3f}, "
        f"mean fact coverage {final.metrics.get('mean_fact_coverage', 0):.3f}, "
        f"contract validity {final.metrics.get('contract_valid_rate', 0):.3f}."
    )

    parts.append("")
    parts.append("## 8. Iteration log")
    for log in iterations:
        parts.append(f"### Iteration {log.iteration}")
        parts.append(
            f"Score {log.score_before:.3f} → {log.score_after:.3f}; "
            f"passed {log.passed_before} → {log.passed_after}; stop: {log.stop_reason or 'n/a'}"
        )
        for record in log.failures:
            parts.append(
                f"- `{record.case_id}` classified **{record.category}**: {record.evidence} "
                f"(LLM note: {record.llm_diagnosis or 'none'})"
            )
        for change in log.changes:
            parts.append(
                f"- Patch **{change.kind}** on `{change.target}` for cases "
                f"{', '.join(change.addressed_case_ids)}: {change.why}"
            )

    parts.append("")
    parts.append("## 9. What still fails")
    if not remaining:
        parts.append("No case fails the final threshold.")
    else:
        parts.append(
            f"{len(remaining)}/{len(final.cases)} cases still fail. This is reported, not hidden:"
        )
        parts.append("")
        parts.append(
            _table(
                [
                    [case.case_id, case.category, f"{case.final_score:.3f}",
                     clip(case.question, 120), clip("; ".join(case.issues) or "judge below threshold", 140)]
                    for case in remaining
                ],
                ["Case", "Category", "Score", "Question", "Reason"],
            )
        )
        for case in remaining[:8]:
            parts.append("")
            parts.append(f"**{case.case_id}** — `{case.category}` — score {case.final_score:.3f}")
            parts.append(f"Q: {case.question}")
            parts.append(f"A: {clip(case.answer, 500) or '(empty)'}")
            parts.append(f"Evidence retrieved: {', '.join(case.retrieved_sources) or 'none'}")

    parts.append("")
    parts.append("## 10. Provider operations and honesty note")
    stats = manifest.provider_stats
    parts.append(
        f"Model `{manifest.model}` at `{manifest.base_url}`: {stats.get('api_calls', 0)} calls, "
        f"{stats.get('input_tokens', 0)} input tokens, {stats.get('output_tokens', 0)} output tokens, "
        f"{stats.get('failed_calls', 0)} failed call(s)."
    )
    for note in manifest.notes:
        parts.append(f"- {note}")
    parts.append("")
    parts.append(
        "Deployment readiness: **"
        + ("TARGET MET" if ready else "NOT READY / PARTIAL")
        + f"** — final score {final.overall_score:.3f} against target {target:.2f}."
    )
    parts.append(
        "The factory uses one small local model for both generation and judging. Deterministic "
        "checks carry more weight than the LLM judge for exactly that reason; no silent fallback "
        "is used when a model call fails."
    )

    path = run_dir / "final_report.md"
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")
    return path
