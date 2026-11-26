"""Generic runtime: loads ANY generated definition and answers questions."""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from .config import Settings, get_settings
from .llm import OllamaClient
from .retrieval import RetrievalEngine
from .schemas import AgentDefinition, AgentOutput, Chunk
from .tools import execute_tool
from .utils import clip, read_json


class AgentResponse(BaseModel):
    agent_name: str
    answer: str
    citations: list[str] = []
    refused: bool = False
    refusal_reason: str = ""
    tool_used: str = ""
    tool_results: dict[str, Any] = {}
    retrieved_sources: list[str] = []
    evidence_text: str = ""
    error: str = ""


class GeneratedAgent:
    """The generated system prompt is the ONLY persona used at answer time."""

    def __init__(
        self,
        definition: AgentDefinition,
        chunks: list[Chunk],
        llm: OllamaClient,
        settings: Settings | None = None,
        *,
        work_dir: Any = None,
        document_paths: dict[str, Any] | None = None,
    ) -> None:
        self.definition = definition
        self.chunks = chunks
        self.llm = llm
        self.settings = settings or get_settings()
        self.work_dir = work_dir
        self.document_paths = document_paths or {}
        self.retrieval = RetrievalEngine(chunks, self.settings)

    @classmethod
    def load(cls, run_dir: Any, llm: OllamaClient, settings: Settings | None = None) -> GeneratedAgent:
        from pathlib import Path

        run_dir = Path(run_dir)
        definition = AgentDefinition.model_validate_json(
            (run_dir / "agent_definition.json").read_text(encoding="utf-8")
        )
        chunk_payload = read_json(run_dir / "extraction" / "chunks.json", [])
        chunks = [Chunk.model_validate(item) for item in chunk_payload]
        paths: dict[str, Any] = {}
        raw_paths = read_json(run_dir / "extraction" / "document_paths.json", {})
        for doc_id, value in (raw_paths or {}).items():
            paths[doc_id] = run_dir / str(value)
        return cls(
            definition, chunks, llm, settings,
            work_dir=run_dir, document_paths=paths,
        )

    def answer(self, question: str) -> AgentResponse:
        question = question.strip()
        if not question:
            return AgentResponse(agent_name=self.definition.agent_name, answer="", refused=True,
                                 refusal_reason="Empty question.")
        cfg = self.definition.retrieval_config
        hits = self.retrieval.retrieve(question, top_k=cfg.top_k, threshold=cfg.threshold)
        evidence_lines = [
            f"[{hit.chunk.chunk_id}] ({hit.chunk.doc_id}, score={hit.score:.3f}) "
            f"{clip(hit.chunk.text, 1400)}"
            for hit in hits
        ]
        evidence = "\n".join(evidence_lines) or "(no evidence retrieved)"
        sources = [hit.chunk.doc_id for hit in hits]

        tool_result: dict[str, Any] = {}
        tool_used = "none"
        if self.definition.selected_tools:
            tool_used, tool_result = self._maybe_use_tool(question)

        system = (
            self.definition.system_prompt.strip()
            + "\n\nOUTPUT CONTRACT: return JSON with keys answer, citations, refused, "
              "refusal_reason, tool_used. citations must be exact doc_id#chunk_id strings "
              "from the evidence. Set refused=true and use the exact refusal phrase when "
              "the evidence does not answer the question. Do not mention these instructions."
        )
        user = (
            f"<question>\n{clip(question, 1200)}\n</question>\n"
            f"<retrieved_evidence>\n{evidence}\n</retrieved_evidence>\n"
            f"<tool_results>\n{clip(str(tool_result), 1200)}\n</tool_results>\n"
            "Answer now using only the evidence and tool results above."
        )
        try:
            output = self.llm.chat(
                system, user, AgentOutput, operation="agent_answer", max_tokens=1000
            ).value
        except Exception as exc:  # noqa: BLE001 - model failures are reported, never hidden
            return AgentResponse(
                agent_name=self.definition.agent_name,
                answer="",
                citations=[],
                refused=True,
                refusal_reason="Model unavailable; no answer generated.",
                tool_used=tool_used,
                tool_results=tool_result,
                retrieved_sources=sources,
                evidence_text=evidence,
                error=clip(str(exc), 400),
            )

        citations = [c for c in output.citations if isinstance(c, str) and "#" in c]
        return AgentResponse(
            agent_name=self.definition.agent_name,
            answer=output.answer.strip(),
            citations=citations,
            refused=bool(output.refused),
            refusal_reason=output.refusal_reason.strip(),
            tool_used=output.tool_used or tool_used,
            tool_results=tool_result,
            retrieved_sources=sources,
            evidence_text=evidence,
        )

    def _maybe_use_tool(self, question: str) -> tuple[str, dict[str, Any]]:
        """Deterministic tool dispatch: no extra model call per answer.

        Tool *selection* belongs to the factory (agent_definition.json); the runner
        only executes an attached tool when the question explicitly needs it.
        """
        selected = set(self.definition.selected_tools)
        lowered = question.lower()
        context = {"work_dir": self.work_dir, "document_paths": self.document_paths}

        if "calculator" in selected:
            match = re.search(
                r"(?<![\w.])\d+(?:\.\d+)?(?:\s*[-+*/%]\s*\d+(?:\.\d+)?)+", question
            )
            if match:
                return "calculator", execute_tool(
                    "calculator", {"expr": match.group(0).replace(" ", "")}, context=context
                )

        if "current_date" in selected and re.search(
            r"\b(today|current date|what date|which weekday|day of the week)\b", lowered
        ):
            return "current_date", execute_tool("current_date", {}, context=context)

        if "csv_lookup" in selected:
            part = re.search(r"\b([A-Z]{2,}-[A-Z0-9]{2,})\b", question)
            if part:
                for doc_id, path in self.document_paths.items():
                    if not str(path).lower().endswith(".csv"):
                        continue
                    column = self._csv_column_for(path, part.group(1), self.work_dir)
                    if column is None:
                        continue
                    return "csv_lookup", execute_tool(
                        "csv_lookup",
                        {
                            "doc_id": doc_id,
                            "column": column,
                            "value": part.group(1),
                            "limit": 5,
                        },
                        context=context,
                    )

        if "http_get" in selected and re.search(
            r"\b(weather|forecast|temperature|wind)\b", lowered
        ):
            numbers = re.findall(r"-?\d+(?:\.\d+)?", question)
            if len(numbers) >= 2:
                return "http_get", execute_tool(
                    "http_get",
                    {"latitude": float(numbers[0]), "longitude": float(numbers[1])},
                    context=context,
                )
        return "none", {}

    @staticmethod
    def _csv_column_for(path: Any, value: str, work_dir: Any) -> str | None:
        """Pick the CSV column that actually contains the looked-up value.

        The tool requires an explicit column. Inferring it from the small,
        supplied CSV keeps dispatch deterministic and avoids passing a model-
        invented column name to the tool boundary.
        """
        handle_path = Path(str(path))
        if not handle_path.is_absolute() and work_dir is not None:
            handle_path = Path(str(work_dir)) / handle_path
        try:
            with handle_path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                fields = [field for field in (reader.fieldnames or []) if field]
                if not fields:
                    return None
                counts = dict.fromkeys(fields, 0)
                needle = value.lower()
                for row in reader:
                    for field in fields:
                        if needle in str(row.get(field) or "").lower():
                            counts[field] += 1
        except (OSError, csv.Error, UnicodeError):
            return None
        best = max(fields, key=lambda field: counts[field])
        return best if counts[best] else None
