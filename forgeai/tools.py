"""Deterministic, explicitly-justified tools for generated agents.

The registry is deliberately small: a tool is attached to an agent only when the
brief or the intake requirements ask for its capability. Execution is defensive
by design -- no tool may follow arbitrary paths or URLs supplied by a model.
"""

from __future__ import annotations

import ast
import csv
import math
import operator
import re
from collections.abc import Callable, Iterator, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

import requests

from .schemas import DocumentInfo, Requirements, ToolSpec

_MAX_EXPR_CHARS = 2_000
_MAX_AST_NODES = 1_000
_MAX_POWER = 10
_MAX_ROWS = 20
_DEFAULT_ROWS = 5


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

TOOL_REGISTRY: dict[str, ToolSpec] = {
    "csv_lookup": ToolSpec(
        name="csv_lookup",
        description=(
            "Query rows in a CSV document supplied with the brief by matching "
            "a value inside a named column (case-insensitive substring)."
        ),
        when_to_use=(
            "The brief asks for a lookup, rows/columns, a catalogue, part number, "
            "inventory, stock or a supplier list, and a CSV document is available."
        ),
        parameters={
            "doc_id": "Identifier of the supplied CSV document.",
            "column": "Name of the CSV column to search.",
            "value": "Case-insensitive substring to match in that column.",
            "limit": "Maximum rows to return (default 5, at most 20).",
        },
    ),
    "calculator": ToolSpec(
        name="calculator",
        description=(
            "Safely evaluate arithmetic with numbers, + - * / ** %, parentheses "
            "and simple signs; names, calls and attributes are rejected."
        ),
        when_to_use="The brief asks to calculate, compute or total costs, discounts or quantities.",
        parameters={"expr": "Arithmetic expression, e.g. '2*(3+4)' or '12.5*3'."},
    ),
    "current_date": ToolSpec(
        name="current_date",
        description="Return the current local date/time as ISO text plus the weekday name.",
        when_to_use="The brief asks for today's date, the current date/day, or an as-of-now timestamp.",
        parameters={},
    ),
    "http_get": ToolSpec(
        name="http_get",
        description=(
            "Fetch current temperature and wind speed from the keyless public "
            "open-meteo forecast API; the endpoint is fixed in code."
        ),
        when_to_use="The brief asks for weather, a forecast, temperature or other live external data.",
        parameters={
            "latitude": "Latitude in degrees, from -90 to 90.",
            "longitude": "Longitude in degrees, from -180 to 180.",
        },
    ),
}


# ---------------------------------------------------------------------------
# Selection
# ---------------------------------------------------------------------------

_CSV_SIGNALS = (
    r"lookup|look\s+up|rows?|columns?|catalogue|catalog|"
    r"part\s+numbers?|inventory|stock|supplier\s+list"
)
_CALC_SIGNALS = (
    r"calculat(?:e|es|ed|ing|ion|ions)|comput(?:e|es|ed|ing|ation|ations)|"
    r"totals?|costs?|discounts?|quantity|arithmetic"
)
_DATE_SIGNALS = r"today|current\s+date|as\s+of\s+now|current\s+day"
_WEATHER_SIGNALS = r"weather|forecasts?|temperatures?|live\s+external\s+data"

_REQUIREMENT_FIELDS = (
    "project_name",
    "scope",
    "audience",
    "tone",
    "must_answer",
    "assumptions",
    "clarification_questions",
    "limitations",
    "gaps",
)
# must_refuse is intentionally excluded: a prohibition is not a tool requirement.


def _flatten_text(value: Any) -> Iterator[str]:
    """Yield every string buried in a requirement field (models, dicts, lists)."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for item in value.values():
            yield from _flatten_text(item)
    elif isinstance(value, (list, tuple, set)):
        for item in value:
            yield from _flatten_text(item)
    elif hasattr(value, "model_dump"):
        yield from _flatten_text(value.model_dump())
    elif hasattr(value, "__dict__"):
        yield from _flatten_text(vars(value))


def _selection_text(brief: str, requirements: Requirements) -> str:
    """Build the lowercased text used for explicit keyword checks."""
    parts = [brief or ""]
    for field in _REQUIREMENT_FIELDS:
        parts.extend(_flatten_text(getattr(requirements, field, None)))
    return " ".join(parts).lower()


def _mentions(text: str, pattern: str) -> bool:
    """Whole-word (or whole-phrase) match against lowercased text."""
    return re.search(r"\b(?:" + pattern + r")\b", text) is not None


def select_tools(
    brief: str, requirements: Requirements, documents: list[DocumentInfo]
) -> dict[str, str]:
    """Return ``{tool_name: reason}`` for only the tools the brief genuinely needs.

    Each capability needs both an explicit textual signal and, for ``csv_lookup``,
    an available CSV document. Unmatched tools are omitted entirely.
    """
    text = _selection_text(brief, requirements)
    selected: dict[str, str] = {}

    has_csv = any(str(getattr(doc, "kind", "")).lower() == "csv" for doc in documents)
    if has_csv and _mentions(text, _CSV_SIGNALS):
        selected["csv_lookup"] = (
            "Brief or requirements ask for a CSV row/column lookup and a CSV document is available."
        )
    if _mentions(text, _CALC_SIGNALS):
        selected["calculator"] = (
            "Brief or requirements ask for arithmetic such as totals, costs or discounts."
        )
    if _mentions(text, _DATE_SIGNALS):
        selected["current_date"] = (
            "Brief or requirements ask for today's date or the current day."
        )
    if _mentions(text, _WEATHER_SIGNALS):
        selected["http_get"] = (
            "Brief or requirements ask for live weather, forecast or temperature data."
        )
    return selected


# ---------------------------------------------------------------------------
# Execution helpers
# ---------------------------------------------------------------------------

def _result(name: str, ok: bool, data: Any, error: str) -> dict[str, Any]:
    """Build the uniform tool result envelope."""
    return {"tool": name, "ok": bool(ok), "data": data, "error": str(error)}


_NODE_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
}
_NODE_UNARYOPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def _eval_arithmetic(node: ast.AST) -> int | float:
    """Recursively evaluate a whitelisted arithmetic AST node."""
    if isinstance(node, ast.Expression):
        return _eval_arithmetic(node.body)
    if isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("only numeric constants are allowed")
        return value
    if isinstance(node, ast.UnaryOp) and type(node.op) in _NODE_UNARYOPS:
        return _NODE_UNARYOPS[type(node.op)](_eval_arithmetic(node.operand))  # type: ignore[operator]
    if isinstance(node, ast.BinOp) and type(node.op) in _NODE_BINOPS:
        left = _eval_arithmetic(node.left)
        right = _eval_arithmetic(node.right)
        return _NODE_BINOPS[type(node.op)](left, right)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
        base = _eval_arithmetic(node.left)
        exponent = _eval_arithmetic(node.right)
        if exponent > _MAX_POWER:
            raise ValueError(f"power above {_MAX_POWER} is not allowed")
        return base**exponent
    raise ValueError(f"unsupported expression element: {type(node).__name__}")


def _run_calculator(args: dict[str, Any], _context: dict[str, Any]) -> dict[str, Any]:
    """Evaluate a safe arithmetic expression and return its numeric value."""
    expr = args.get("expr")
    if not isinstance(expr, str) or not expr.strip():
        raise ValueError("expr must be a non-empty string")
    if len(expr) > _MAX_EXPR_CHARS:
        raise ValueError(f"expr exceeds {_MAX_EXPR_CHARS} characters")
    tree = ast.parse(expr, mode="eval")
    if len(list(ast.walk(tree))) > _MAX_AST_NODES:
        raise ValueError("expression is too complex")
    value = _eval_arithmetic(tree)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("result is not a number")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("result is not finite")
    return {"expr": expr, "value": value}


def _safe_doc_id(doc_id: Any) -> str:
    """Validate a document id used for the fallback path lookup."""
    if not isinstance(doc_id, str) or not doc_id.strip():
        raise ValueError("doc_id must be a non-empty string")
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", doc_id).strip("._")
    if not safe or safe in {".", ".."}:
        raise ValueError("invalid doc_id")
    return safe


def _resolve_document_path(doc_id: Any, context: Mapping[str, Any]) -> Path:
    """Resolve a document id to a context-supplied path; never trust tool args."""
    safe_id = _safe_doc_id(doc_id)
    mapping = context.get("document_paths") or {}
    if not isinstance(mapping, Mapping):
        raise TypeError("document_paths must be a mapping")
    if doc_id in mapping:
        path = Path(str(mapping[doc_id]))
        if not path.is_absolute() and context.get("work_dir") is not None:
            path = Path(str(context["work_dir"])) / path
        return path
    work_dir = context.get("work_dir")
    if work_dir is None:
        raise ValueError("doc_id is not in document_paths and no work_dir was supplied")
    return Path(str(work_dir)) / "documents" / f"{safe_id}.csv"


def _run_csv_lookup(args: dict[str, Any], context: Mapping[str, Any]) -> dict[str, Any]:
    """Find rows in a mapped CSV document by case-insensitive substring match."""
    doc_id = args.get("doc_id")
    path = _resolve_document_path(doc_id, context)
    column = args.get("column")
    if not isinstance(column, str) or not column.strip():
        raise ValueError("column must be a non-empty string")
    value = args.get("value")
    if not isinstance(value, str) or not value.strip():
        raise ValueError("value must be a non-empty string")
    needle = value.strip().lower()
    try:
        limit = int(args.get("limit", _DEFAULT_ROWS))
    except (TypeError, ValueError) as exc:
        raise ValueError("limit must be an integer") from exc
    limit = max(1, min(_MAX_ROWS, limit))

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = [field for field in (reader.fieldnames or []) if field is not None]
        if not fields:
            raise ValueError(f"CSV '{doc_id}' has no header row")
        field = next((name for name in fields if name == column), None)
        if field is None:
            lowered = column.strip().lower()
            field = next(
                (name for name in fields if name.strip().lower() == lowered), None
            )
        if field is None:
            raise ValueError(f"column '{column}' not found in CSV '{doc_id}'")

        rows: list[dict[str, str]] = []
        for row in reader:
            cell = str(row.get(field) or "")
            if needle in cell.lower():
                rows.append({key: val for key, val in row.items() if key is not None})
                if len(rows) >= limit:
                    break

    return {
        "doc_id": str(doc_id),
        "column": field,
        "value": value.strip(),
        "count": len(rows),
        "rows": rows,
    }


def _run_current_date(_args: dict[str, Any], _context: Mapping[str, Any]) -> dict[str, Any]:
    """Return the current local ISO timestamp and weekday name."""
    now = datetime.now().astimezone()
    return {"iso": now.isoformat(timespec="seconds"), "weekday": now.strftime("%A")}


def _coordinate(args: dict[str, Any], key: str, low: float, high: float) -> float:
    """Validate one finite coordinate from tool arguments."""
    raw = args.get(key)
    if raw is None or isinstance(raw, bool):
        raise ValueError(f"{key} must be a finite number")
    try:
        number = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{key} must be a finite number") from exc
    if not math.isfinite(number) or not low <= number <= high:
        raise ValueError(f"{key} must be between {low} and {high}")
    return number


def _run_http_get(args: dict[str, Any], _context: Mapping[str, Any]) -> dict[str, Any]:
    """Fetch current weather from the fixed keyless open-meteo forecast endpoint."""
    latitude = _coordinate(args, "latitude", -90.0, 90.0)
    longitude = _coordinate(args, "longitude", -180.0, 180.0)
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={latitude}&longitude={longitude}"
        "&current=temperature_2m,wind_speed_10m"
    )
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    payload = response.json()
    current = payload.get("current", {}) if isinstance(payload, dict) else {}
    return {"current": current}


_HANDLERS: dict[str, Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]]] = {
    "csv_lookup": _run_csv_lookup,
    "calculator": _run_calculator,
    "current_date": _run_current_date,
    "http_get": _run_http_get,
}


def execute_tool(name: str, args: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    """Execute a registered tool and always return a uniform result envelope.

    ``{'tool': name, 'ok': bool, 'data': ..., 'error': ''}`` is returned even for
    unknown tools or validation failures; no exception escapes this function.
    """
    safe_args = args if isinstance(args, Mapping) else {}
    safe_context = context if isinstance(context, Mapping) else {}
    try:
        handler = _HANDLERS.get(name)
        if handler is None:
            return _result(name, False, None, f"Unknown tool '{name}'.")
        data = handler(dict(safe_args), dict(safe_context))
        return _result(name, True, data, "")
    except Exception as exc:  # noqa: BLE001 - defensive boundary: tools never crash the run
        return _result(name, False, None, f"{type(exc).__name__}: {exc}")
