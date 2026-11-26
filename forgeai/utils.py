"""Small deterministic helpers used across stages."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

_WORD = re.compile(r"[a-z0-9]+")


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return default


def tokens(text: str) -> set[str]:
    return set(_WORD.findall(text.lower()))


def normalize(text: str) -> str:
    return " ".join(text.lower().split())


def contains_fact(haystack: str, fact: str) -> bool:
    """Robust-enough check that a short expected fact is present in an answer."""
    needle = normalize(fact)
    if not needle:
        return False
    if needle in normalize(haystack):
        return True
    a, b = tokens(haystack), tokens(fact)
    if not b:
        return False
    return len(a & b) / len(b) >= 0.75


def overlap_score(a: str, b: str) -> float:
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(tb)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_id(text: str, max_chars: int = 40) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return (slug or "item")[:max_chars]


def clip(text: str, limit: int = 2000) -> str:
    text = str(text)
    return text if len(text) <= limit else text[:limit] + f" ...[clipped {len(text) - limit} chars]"
