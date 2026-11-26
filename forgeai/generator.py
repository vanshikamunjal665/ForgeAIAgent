"""Stage 3: generate a declarative, domain-neutral agent definition."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from pydantic import BaseModel, Field

from .config import Settings, get_settings
from .llm import OllamaClient
from .prompts import render
from .schemas import (
    AgentDefinition,
    GroundabilityReport,
    OutputContract,
    Requirements,
    RetrievalConfig,
)
from .utils import clip, safe_id


class AgentBlueprint(BaseModel):
    agent_name: str
    system_prompt: str
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    output_contract: OutputContract = Field(default_factory=OutputContract)
    selected_tools: list[str] = Field(default_factory=list)
    must_refuse: list[str] = Field(default_factory=list)
    generation_notes: list[str] = Field(default_factory=list)


class AgentGenerator:
    def __init__(self, llm: OllamaClient, settings: Settings | None = None) -> None:
        self.llm = llm
        self.settings = settings or get_settings()

    def generate(
        self,
        brief: str,
        requirements: Requirements,
        groundability: GroundabilityReport,
        ingestion: Any,
        allowed_tools: dict[str, str],
    ) -> AgentDefinition:
        inventory = "\n".join(
            f"{doc.doc_id} | {doc.filename} | {doc.kind}" for doc in ingestion.documents
        ) or "(no documents)"
        tool_lines = "\n".join(
            f"- {name}: {self._tool_when(name)}" for name in allowed_tools
        ) or "(none allowed for this brief)"
        defaults = RetrievalConfig(
            top_k=self.settings.forgeai_top_k,
            threshold=self.settings.forgeai_threshold,
            chunk_chars=self.settings.forgeai_chunk_chars,
            overlap=self.settings.forgeai_chunk_overlap,
        )
        system = render("agent_system")
        user = render(
            "agent_user",
            brief=brief,
            requirements=json.dumps(
                requirements.model_dump(mode="json", exclude={"gaps"}), ensure_ascii=False
            ),
            ground_status=groundability.status,
            unsupported=", ".join(groundability.unsupported_topics) or "(none)",
            inventory=inventory,
            tools=tool_lines,
            top_k=defaults.top_k,
            threshold=defaults.threshold,
            chunk_chars=defaults.chunk_chars,
            overlap=defaults.overlap,
            refusal_phrase=OutputContract().refusal_phrase,
        )
        blueprint = self.llm.chat(
            system, user, AgentBlueprint, operation="blueprint", max_tokens=2400
        ).value

        notes = list(blueprint.generation_notes)
        requested = [name for name in blueprint.selected_tools if name in allowed_tools]
        dropped = [name for name in blueprint.selected_tools if name not in allowed_tools]
        if dropped:
            notes.append(f"Dropped unauthorised tools: {', '.join(dropped)} (not justified by brief).")
        selected = [name for name in allowed_tools if name in requested]

        retrieval = blueprint.retrieval
        retrieval.top_k = max(1, min(12, retrieval.top_k))
        retrieval.threshold = max(0.0, min(0.3, retrieval.threshold))
        retrieval.chunk_chars = max(300, min(3000, retrieval.chunk_chars))
        retrieval.overlap = max(0, min(400, retrieval.overlap))
        retrieval.strategy = "paragraph"

        contract = blueprint.output_contract
        contract.max_words = max(80, min(300, contract.max_words))
        contract.required_keys = ["answer", "citations", "refused"]
        contract.citation_format = "doc_id#chunk_id"

        prompt = blueprint.system_prompt.strip()
        # The local model sometimes invents a concrete example citation such as
        # "handbook_ab12#1"; that wrong example is then copied into answers.
        # Normalise every example to the documented abstract format.
        prompt, examples_fixed = re.subn(
            r"\b[\w-]+#\d+\b", "doc_id#chunk_id", prompt
        )
        if examples_fixed:
            notes.append(
                f"Normalised {examples_fixed} invented example citation(s) to doc_id#chunk_id."
            )
        phrase = contract.refusal_phrase
        if phrase not in prompt:
            prompt += (
                f"\nWhen the evidence does not cover the question, reply exactly: '{phrase}' "
                "and do not guess."
            )
        required_rules = [
            "Use only the supplied evidence chunks; never use outside knowledge for facts.",
            f"Cite evidence as {contract.citation_format} in the citations list.",
            "Answer in the required JSON shape with keys answer, citations, refused.",
        ]
        for rule in required_rules:
            if rule not in prompt:
                prompt += "\n" + rule
        must_refuse = list(dict.fromkeys(requirements.must_refuse + blueprint.must_refuse))

        agent_name = blueprint.agent_name.strip() or safe_id(requirements.project_name, 30)
        digest = hashlib.sha256(brief.encode("utf-8")).hexdigest()[:6]
        return AgentDefinition(
            agent_id=f"agt_{safe_id(agent_name, 22)}_{digest}",
            agent_name=agent_name,
            system_prompt=clip(prompt, 4000),
            retrieval_config=retrieval,
            selected_tools=selected,
            tool_reasons={name: allowed_tools[name] for name in selected},
            output_contract=contract,
            must_answer_topics=[t.topic for t in requirements.must_answer],
            must_refuse=must_refuse,
            generation_notes=[clip(n, 240) for n in notes[:5]],
        )

    @staticmethod
    def _tool_when(name: str) -> str:
        return {
            "csv_lookup": "look up rows in a supplied CSV document",
            "calculator": "compute arithmetic totals or discounts",
            "current_date": "resolve today's date or weekday",
            "http_get": "fetch live weather values from open-meteo",
        }.get(name, "registered tool")
