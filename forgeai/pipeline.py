"""Single orchestration pipeline shared by the CLI and the chat runner."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import Settings, ensure_directories, get_settings
from .critic import Optimizer
from .evalgen import EvaluationGenerator
from .generator import AgentGenerator
from .groundability import GroundabilityGuard
from .ingest import Ingestion
from .intake import IntakeInterviewer, QuestionCallback
from .judge import HybridJudge
from .llm import ConnectionStatus, LLMError, OllamaClient
from .report import write_report
from .retrieval import RetrievalEngine
from .runner import GeneratedAgent
from .schemas import (
    AgentDefinition,
    EvalSuite,
    GroundabilityReport,
    IterationLog,
    Manifest,
    Requirements,
    Scorecard,
)
from .tools import select_tools
from .utils import write_json

ProgressCallback = Callable[[str, str, int], None]


@dataclass
class RunResult:
    run_id: str
    run_dir: Path
    brief: str
    model: str
    requirements: Requirements
    groundability: GroundabilityReport
    definition: AgentDefinition
    suite: EvalSuite
    initial: Scorecard
    final: Scorecard
    iterations: list[IterationLog] = field(default_factory=list)
    manifest: Manifest | None = None


class FactoryPipeline:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        ensure_directories(self.settings)

    @staticmethod
    def new_run_id() -> str:
        now = datetime.now(timezone.utc)
        digest = hashlib.sha256(now.isoformat().encode("utf-8")).hexdigest()[:6]
        return f"forgeai-{now.strftime('%Y%m%d-%H%M%S')}-{digest}"

    @staticmethod
    def _progress(stage: str, message: str, percent: int, callback: ProgressCallback | None) -> None:
        print(f"[{percent:3d}%] {stage:<14} {message}", flush=True)
        if callback:
            callback(stage, message, percent)

    def find_run_dir(self, run_id: str) -> Path:
        candidate = Path(run_id)
        if (candidate / "agent_definition.json").exists():
            return candidate.resolve()
        direct = self.settings.runs_dir / run_id
        if (direct / "agent_definition.json").exists():
            return direct
        roots = [
            (self.settings.runs_dir, "*/manifest.json"),
            (self.settings.runs_dir.parent / "demos", "*/run/manifest.json"),
        ]
        for root, pattern in roots:
            for manifest_path in root.glob(pattern):
                payload = json.loads(manifest_path.read_text(encoding="utf-8"))
                if payload.get("run_id") == run_id:
                    return manifest_path.parent
        raise FileNotFoundError(f"Run '{run_id}' was not found under {self.settings.runs_dir} or demos")

    def list_runs(self) -> list[dict[str, Any]]:
        runs = []
        manifests = list(self.settings.runs_dir.glob("*/manifest.json"))
        manifests += list((self.settings.runs_dir.parent / "demos").glob("*/run/manifest.json"))
        for manifest_path in sorted(manifests):
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            final = manifest_path.parent / "final_scorecard.json"
            score = None
            if final.exists():
                score = json.loads(final.read_text(encoding="utf-8")).get("overall_score")
            runs.append(
                {
                    "run_id": payload.get("run_id"),
                    "status": payload.get("status"),
                    "model": payload.get("model"),
                    "score": score,
                    "run_dir": str(manifest_path.parent),
                }
            )
        return runs

    def run(
        self,
        brief: str,
        documents: list[Path | str],
        *,
        output_dir: Path | str | None = None,
        interactive: bool = False,
        answers: dict[str, str] | None = None,
        question_callback: QuestionCallback | None = None,
        progress_callback: ProgressCallback | None = None,
        project_name: str | None = None,
    ) -> RunResult:
        brief = brief.strip()
        if not brief:
            raise ValueError("A non-empty brief is required")
        paths = [Path(item) for item in documents]
        if not paths:
            raise ValueError("At least one document is required")

        run_id = self.new_run_id()
        run_dir = Path(output_dir).resolve() if output_dir else self.settings.runs_dir / run_id
        if (run_dir / "manifest.json").exists():
            run_dir = run_dir / run_id
        for folder in ("", "input", "documents", "extraction", "iteration_logs", "scorecards"):
            (run_dir / folder).mkdir(parents=True, exist_ok=True)

        llm = OllamaClient(self.settings)
        manifest = Manifest(
            run_id=run_id,
            brief=brief,
            model=self.settings.forgeai_model,
            base_url=self.settings.forgeai_base_url,
            notes=[
                "Local-only: no API keys, no cloud fallback, no silent deterministic answer substitution."
            ],
        )
        write_json(run_dir / "manifest.json", manifest.model_dump(mode="json"))
        progress = lambda stage, message, percent: self._progress(stage, message, percent, progress_callback)

        try:
            progress("START", f"ForgeAI run {run_id}", 2)
            status: ConnectionStatus = llm.check()
            if not status.available:
                raise LLMError(status.detail)
            progress("OLLAMA", status.detail, 6)

            write_json(
                run_dir / "input" / "brief.json",
                {"brief": brief, "interactive": interactive, "answers": answers or {},
                 "project_name": project_name},
            )
            ingestion = Ingestion(self.settings).ingest(paths, run_dir)
            if not ingestion.chunks:
                raise ValueError(
                    "No usable documents with extractable text were found. "
                    f"Skipped: {ingestion.stats.get('skipped', [])}. "
                    "Check that the --documents paths expand to real files."
                )
            manifest.documents = ingestion.documents
            relative_paths = {
                doc_id: path.relative_to(run_dir).as_posix()
                for doc_id, path in ingestion.copied_files.items()
                if path.is_relative_to(run_dir)
            }
            write_json(run_dir / "extraction" / "document_paths.json", relative_paths)
            progress(
                "DOCUMENTS",
                f"{ingestion.stats['usable_document_count']} usable document(s), "
                f"{ingestion.stats['chunk_count']} chunk(s)",
                16,
            )

            retrieval = RetrievalEngine(ingestion.chunks, self.settings)
            requirements = IntakeInterviewer(llm, self.settings).run(
                brief,
                ingestion,
                answers=answers,
                interactive_callback=question_callback if interactive else None,
                project_name=project_name,
            )
            write_json(run_dir / "input" / "requirements.json", requirements.model_dump(mode="json"))
            progress(
                "INTAKE",
                f"{len(requirements.must_answer)} topic(s), "
                f"{len(requirements.clarification_questions)} question(s)",
                30,
            )

            groundability = GroundabilityGuard(llm, self.settings).analyse(
                brief, requirements, retrieval
            )
            write_json(run_dir / "input" / "requirements.json", requirements.model_dump(mode="json"))
            write_json(run_dir / "groundability.json", groundability.model_dump(mode="json"))
            progress(
                "GROUNDABILITY",
                f"{groundability.status}: {len(groundability.unsupported_topics)} unsupported topic(s)",
                42,
            )

            allowed_tools = select_tools(brief, requirements, ingestion.documents)
            definition = AgentGenerator(llm, self.settings).generate(
                brief, requirements, groundability, ingestion, allowed_tools
            )
            write_json(run_dir / "agent_definition.json", definition.model_dump(mode="json"))
            write_json(
                run_dir / "tool_registry.json",
                {
                    "selected": {name: reason for name, reason in definition.tool_reasons.items()},
                    "justification_rules": "Registry tools are attached only on explicit brief signals; "
                                          "the generator may drop, but never add, tools.",
                },
            )
            progress("BLUEPRINT", f"Agent '{definition.agent_name}' generated", 56)

            suite = EvaluationGenerator(llm, self.settings).generate(
                requirements, groundability, ingestion, retrieval
            )
            write_json(run_dir / "generated_evals.json", suite.model_dump(mode="json"))
            progress("EVALS", f"{len(suite.cases)} validated eval case(s)", 66)

            agent = GeneratedAgent(
                definition, ingestion.chunks, llm, self.settings,
                work_dir=run_dir, document_paths=relative_paths,
            )
            judge = HybridJudge(llm, self.settings)
            initial = judge.judge_suite(agent, suite, stage="initial")
            write_json(run_dir / "initial_scorecard.json", initial.model_dump(mode="json"))
            progress("JUDGE", f"Initial score {initial.overall_score:.3f}", 78)

            final, iterations = Optimizer(llm, self.settings).optimise(
                agent, suite, initial, judge, run_dir
            )
            write_json(run_dir / "final_scorecard.json", final.model_dump(mode="json"))
            progress("OPTIMIZE", f"{len(iterations)} iteration(s), final {final.overall_score:.3f}", 90)

            manifest.provider_stats = llm.stats()
            if suite.generation_summary.get("fallback_cases", 0):
                manifest.notes.append(
                    f"{suite.generation_summary['fallback_cases']} eval case(s) used deterministic "
                    "fallback from validated source sentences; this is reported in the eval summary."
                )
            if final.llm_score is None:
                manifest.notes.append(
                    "LLM judge did not complete; all reported scores are deterministic-only."
                )
            if groundability.unsupported_topics:
                manifest.notes.append(
                    "Unsupported brief topics were converted into explicit refusal boundaries."
                )
            manifest.status = "COMPLETED"
            write_json(run_dir / "manifest.json", manifest.model_dump(mode="json"))
            write_report(
                run_dir,
                manifest=manifest, brief=brief, requirements=requirements,
                groundability=groundability, definition=agent.definition,
                tools={name: reason for name, reason in definition.tool_reasons.items()},
                suite=suite, initial=initial, final=final, iterations=iterations, llm=llm,
            )
            progress("COMPLETE", f"Artifacts in {run_dir}", 100)
            return RunResult(
                run_id=run_id, run_dir=run_dir, brief=brief,
                model=manifest.model, requirements=requirements, groundability=groundability,
                definition=agent.definition, suite=suite, initial=initial, final=final,
                iterations=iterations, manifest=manifest,
            )
        except Exception as exc:
            manifest.status = "FAILED"
            manifest.error = str(exc)
            write_json(run_dir / "manifest.json", manifest.model_dump(mode="json"))
            raise
