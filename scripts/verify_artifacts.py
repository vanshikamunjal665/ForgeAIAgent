"""Verify that a demo run contains the complete, honest artifact set."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

REQUIRED = [
    "manifest.json",
    "input/brief.json",
    "input/requirements.json",
    "groundability.json",
    "agent_definition.json",
    "tool_registry.json",
    "generated_evals.json",
    "extraction/documents.json",
    "extraction/chunks.json",
    "initial_scorecard.json",
    "final_scorecard.json",
    "scorecards/all.json",
    "final_report.md",
    "llm_calls.jsonl",
]


def verify(run_dir: Path) -> list[str]:
    problems: list[str] = []
    for item in REQUIRED:
        if not (run_dir / item).exists():
            problems.append(f"missing {item}")
    load = lambda name: json.loads((run_dir / name).read_text(encoding="utf-8"))
    try:
        suite = load("generated_evals.json")
        cases = suite["cases"]
        if len(cases) < 20:
            problems.append(f"only {len(cases)} eval cases")
        counts = Counter(case["category"] for case in cases)
        for category in ("answerable", "refusal", "ambiguous", "cross_document"):
            if counts.get(category, 0) < 1:
                problems.append(f"no {category} cases")
        for case in cases:
            if not case["case_id"] or not case["question"].strip():
                problems.append("eval case missing id or question")
            if case["should_refuse"] and (case["key_facts"] or case["expected_sources"]):
                problems.append(f"refusal case has facts: {case['case_id']}")
    except (KeyError, ValueError, OSError) as exc:
        problems.append(f"bad eval suite: {exc}")
    try:
        definition = load("agent_definition.json")
        if not definition.get("system_prompt", "").strip():
            problems.append("empty system prompt")
        if not definition.get("output_contract", {}).get("required_keys"):
            problems.append("no output contract")
        if set(definition.get("selected_tools", [])) - {
            "csv_lookup", "calculator", "current_date", "http_get"
        }:
            problems.append("unregistered tool attached")
    except (KeyError, ValueError, OSError) as exc:
        problems.append(f"bad definition: {exc}")
    logs = sorted((run_dir / "iteration_logs").glob("iteration_*.json"))
    if len(logs) > 3:
        problems.append(f"{len(logs)} iterations exceeds the hard cap")
    for path in logs:
        payload = load(f"iteration_logs/{path.name}")
        if "score_before" not in payload or "score_after" not in payload or not payload.get("changes"):
            problems.append(f"incomplete iteration log: {path.name}")
    final = load("final_scorecard.json")
    report = (run_dir / "final_report.md").read_text(encoding="utf-8")
    if final["total_cases"] != len(cases):
        problems.append("scorecard case count mismatch")
    if "What still fails" not in report or "Deployment readiness" not in report:
        problems.append("report is not honest/complete")
    if final.get("overall_score", 0) == 1.0 and "No case fails" not in report:
        problems.append("suspicious perfect score")
    return problems


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    failed = False
    for demo in ("hr_policy", "ship_spares"):
        run_dir = root / "demos" / demo / "run"
        if not run_dir.exists() or not (run_dir / "final_scorecard.json").exists():
            print(f"{demo}: NOT VERIFIED (run still in progress or absent)")
            failed = True
            continue
        problems = verify(run_dir)
        if problems:
            print(f"{demo}: FAIL")
            for problem in problems:
                print(f"  - {problem}")
            failed = True
        else:
            final = json.loads((run_dir / "final_scorecard.json").read_text(encoding="utf-8"))
            print(
                f"{demo}: PASS ({final['total_cases']} cases, "
                f"final score {final['overall_score']:.3f})"
            )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
