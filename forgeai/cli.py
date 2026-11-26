"""ForgeAI CLI: factory runs and the generic chat runner."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .config import get_settings
from .llm import OllamaClient
from .pipeline import FactoryPipeline
from .runner import GeneratedAgent
from .utils import read_json


def _ask_questions(questions: list[str]) -> dict[str, str]:
    print("\nIntake questions (press Enter to accept the recorded assumption):")
    answers: dict[str, str] = {}
    for question in questions:
        answers[question] = input(f"  Q: {question}\n  A: ").strip()
    return answers


def _load_answers(raw: str | None) -> dict[str, str]:
    if not raw:
        return {}
    path = Path(raw)
    if path.exists():
        payload = read_json(path, {}) or {}
        if isinstance(payload, dict) and "answers" in payload:
            return {str(k): str(v) for k, v in payload["answers"].items()}
        return {str(k): str(v) for k, v in payload.items()}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"--answers must be JSON or a JSON file path: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError("--answers must be a JSON object")  # noqa: TRY004 - user input error
    return {str(k): str(v) for k, v in payload.items()}


def _print_response(response: Any) -> None:
    print(f"\n[{response.agent_name} | refused={response.refused} | tool={response.tool_used}]")
    print(response.answer or "(no answer generated)")
    if response.citations:
        print("Citations: " + ", ".join(response.citations))
    if response.refusal_reason:
        print(f"Refusal: {response.refusal_reason}")
    if response.tool_results:
        print("Tool output: " + json.dumps(response.tool_results, ensure_ascii=False)[:1200])
    if response.error:
        print(f"Error: {response.error}")


def cmd_check(args: argparse.Namespace) -> int:
    status = OllamaClient().check()
    print(json.dumps(status.__dict__, indent=2))
    return 0 if status.available else 1


def cmd_run(args: argparse.Namespace) -> int:
    try:
        brief = Path(args.brief_file).read_text(encoding="utf-8") if args.brief_file else args.brief
        answers = _load_answers(args.answers)
        result = FactoryPipeline().run(
            brief or "",
            [Path(p) for p in args.documents],
            output_dir=Path(args.output) if args.output else None,
            interactive=args.interactive,
            answers=answers,
            question_callback=_ask_questions if args.interactive else None,
            project_name=args.project_name,
        )
    except (ValueError, FileNotFoundError, OSError) as exc:
        print(f"ForgeAI run failed: {exc}", file=sys.stderr)
        return 1
    print("\nForgeAI run complete.")
    print(
        json.dumps(
            {
                "run_id": result.run_id,
                "run_dir": str(result.run_dir),
                "agent": result.definition.agent_name,
                "model": result.model,
                "initial_score": result.initial.overall_score,
                "final_score": result.final.overall_score,
                "iterations": len(result.iterations),
                "cases": len(result.suite.cases),
                "report": str(result.run_dir / "final_report.md"),
            },
            indent=2,
        )
    )
    return 0


def cmd_chat(args: argparse.Namespace) -> int:
    try:
        run_dir = FactoryPipeline().find_run_dir(args.run)
        manifest = read_json(run_dir / "manifest.json", {}) or {}
        settings = get_settings().model_copy(
            update={"forgeai_model": manifest.get("model") or get_settings().forgeai_model,
                    "forgeai_base_url": manifest.get("base_url") or get_settings().forgeai_base_url}
        )
        agent = GeneratedAgent.load(run_dir, OllamaClient(settings), settings)
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"Could not load agent: {exc}", file=sys.stderr)
        return 1
    if args.question:
        _print_response(agent.answer(args.question))
        return 0
    print(f"Chatting with {agent.definition.agent_name}. Type 'exit' to quit.")
    while True:
        try:
            question = input("\nYou: ").strip()
        except EOFError:
            break
        if question.lower() in {"exit", "quit", ":q"}:
            break
        if question:
            _print_response(agent.answer(question))
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    runs = FactoryPipeline().list_runs()
    if not runs:
        print("No ForgeAI runs recorded yet.")
        return 0
    for run in runs:
        print(
            f"{run['run_id']}  {run['status']:<10} score={run.get('score')} "
            f"model={run.get('model')} dir={run['run_dir']}"
        )
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    run_dir = FactoryPipeline().find_run_dir(args.run)
    payload = {
        "manifest": read_json(run_dir / "manifest.json", {}),
        "requirements": read_json(run_dir / "input" / "requirements.json", {}),
        "groundability": read_json(run_dir / "groundability.json", {}),
        "agent_definition": read_json(run_dir / "agent_definition.json", {}),
        "initial_scorecard": read_json(run_dir / "initial_scorecard.json", {}),
        "final_scorecard": read_json(run_dir / "final_scorecard.json", {}),
        "report": str(run_dir / "final_report.md"),
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False, default=str)[:20000])
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="forgeai", description="ForgeAI — builds tested agents with local Ollama.")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="Check Ollama and the configured model")
    check.set_defaults(func=cmd_check)

    run = sub.add_parser("run", help="Run the autonomous factory unattended")
    run.add_argument("--brief", help="One-paragraph agent brief")
    run.add_argument("--brief-file", help="Read the brief from a text file")
    run.add_argument("--documents", nargs="+", required=True, help="PDF/DOCX/CSV/TXT/MD documents")
    run.add_argument("--output", help="Output directory (default runs/<run_id>)")
    run.add_argument("--interactive", action="store_true", help="Ask clarifying questions on the CLI")
    run.add_argument("--answers", help="JSON object or JSON file of clarification answers")
    run.add_argument("--project-name")
    run.set_defaults(func=cmd_run)

    chat = sub.add_parser("chat", help="Chat with any generated agent definition")
    chat.add_argument("--run", required=True, help="Run id or run directory")
    chat.add_argument("--question", help="Single question; omit for interactive chat")
    chat.set_defaults(func=cmd_chat)

    listing = sub.add_parser("list", help="List stored runs")
    listing.set_defaults(func=cmd_list)

    show = sub.add_parser("show", help="Show the artifacts of a run")
    show.add_argument("--run", required=True)
    show.set_defaults(func=cmd_show)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
