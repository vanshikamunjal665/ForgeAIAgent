"""Stage 1: intake interviewer and structured requirements."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel

from .config import Settings, get_settings
from .llm import OllamaClient
from .prompts import render
from .schemas import Gap, Requirements, Topic
from .utils import clip, safe_id

QuestionCallback = Callable[[list[str]], dict[str, str]]


class IntakeVerdict(BaseModel):
    project_name: str
    scope: str
    audience: str
    tone: str
    must_answer: list[Topic]
    must_refuse: list[str]
    assumptions: list[str]
    clarification_questions: list[str]
    limitations: list[str]
    gaps: list[Gap]


class IntakeInterviewer:
    def __init__(self, llm: OllamaClient, settings: Settings | None = None) -> None:
        self.llm = llm
        self.settings = settings or get_settings()

    def _inventory(self, ingestion: Any) -> str:
        headings: dict[str, list[str]] = {}
        for chunk in ingestion.chunks:
            if chunk.section:
                doc_sections = headings.setdefault(chunk.doc_id, [])
                if chunk.section not in doc_sections and len(doc_sections) < 8:
                    doc_sections.append(chunk.section)
        lines = []
        for doc in ingestion.documents:
            section_text = ", ".join(headings.get(doc.doc_id, [])) or "(no headings detected)"
            lines.append(
                f"{doc.doc_id} | {doc.filename} | {doc.kind} | {doc.chars} chars | "
                f"headings: {clip(section_text, 300)}"
            )
        return "\n".join(lines) or "(no usable documents)"

    def run(
        self,
        brief: str,
        ingestion: Any,
        *,
        answers: dict[str, str] | None = None,
        interactive_callback: QuestionCallback | None = None,
        project_name: str | None = None,
    ) -> Requirements:
        answers = answers or {}
        system = render("intake_system", max_questions=self.settings.forgeai_max_questions)
        user = render(
            "intake_user",
            brief=brief,
            inventory=self._inventory(ingestion),
            answers=json.dumps(answers, ensure_ascii=False) or "(none)",
            project_name=project_name or "derived from brief",
        )
        verdict = self.llm.chat(
            system, user, IntakeVerdict, operation="intake", max_tokens=2000
        ).value

        questions = list(dict.fromkeys(q.strip() for q in verdict.clarification_questions if q.strip()))
        questions = questions[: self.settings.forgeai_max_questions]
        limitations = list(verdict.limitations)
        assumptions = list(verdict.assumptions)

        if interactive_callback and questions:
            collected = interactive_callback(questions) or {}
            for question, answer in collected.items():
                if answer.strip():
                    assumptions.append(f"Requester clarified '{question}': {answer.strip()}")
            unanswered = [q for q in questions if not str(collected.get(q, "")).strip()]
            limitations.append(
                f"{len(unanswered)} clarifying question(s) left unanswered in interactive mode; "
                "recorded as assumptions."
            )
        elif questions:
            limitations.append(
                f"{len(questions)} clarifying question(s) recorded but unanswered in unattended mode; "
                "recorded as assumptions."
            )

        must_refuse = list(dict.fromkeys(x.strip() for x in verdict.must_refuse if x.strip()))
        if not must_refuse:
            must_refuse = ["Requests unrelated to the documented scope"]
        must_answer = [t for t in verdict.must_answer if t.topic.strip()]
        if not must_answer:
            must_answer = [
                Topic(topic=f"Information in {doc.filename}", detail="Document content")
                for doc in ingestion.documents[:8]
            ]
            limitations.append("No must-answer topics were extracted; fell back to document titles.")

        return Requirements(
            project_name=(project_name or verdict.project_name or safe_id(brief, 30)).strip(),
            scope=verdict.scope.strip() or brief,
            audience=verdict.audience.strip() or "general users",
            tone=verdict.tone.strip() or "clear and professional",
            must_answer=must_answer,
            must_refuse=must_refuse,
            assumptions=assumptions,
            clarification_questions=questions,
            limitations=limitations,
            gaps=verdict.gaps,
        )
