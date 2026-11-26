"""Committed prompt templates. Missing placeholders fail loudly."""

from __future__ import annotations

import string
from pathlib import Path

PROMPT_DIR = Path(__file__).resolve().parent / "prompts"


def render(name: str, **values: object) -> str:
    path = PROMPT_DIR / f"{name}.txt"
    if not path.exists():
        raise FileNotFoundError(f"Missing committed prompt template: {path}")
    template = string.Template(path.read_text(encoding="utf-8"))
    try:
        return template.substitute(**values)
    except KeyError as exc:
        raise ValueError(f"Prompt '{name}' missing placeholder {exc}") from exc


def available_prompts() -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob("*.txt"))
