"""Bundle real, committed demo artifacts into JSON for the static HF Space.

Nothing here invents data: every file is read from the persisted demo runs
through the same artifact readers used by the API. Live actions (chat,
preview, factory runs) are deliberately not bundled.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from api import services
from forgeai.config import get_settings


def safe_artifact_name(relative_path: str) -> str:
    """Map an artifact path to a stable filename for static hosting."""
    return re.sub(r"[^A-Za-z0-9._-]+", "__", relative_path) + ".json"


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def build(output: Path) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=True)
    demo_runs = []
    for item in services.list_runs():
        run_dir = item.get("run_dir", "")
        if "demos" not in Path(run_dir).parts:
            continue
        demo_runs.append(item)

    _write_json(
        output / "health.json",
        {
            "available": False,
            "model": get_settings().forgeai_model,
            "detail": "Static Space: live Ollama is not hosted here. Run the FastAPI + Ollama stack locally to enable factory and chat.",
            "models": [],
        },
    )
    _write_json(output / "project.json", services.project_info())
    _write_json(output / "config.json", services.settings_payload())
    _write_json(output / "runs.json", demo_runs)

    for summary in demo_runs:
        run_id = summary["run_id"]
        run_root = output / "runs" / run_id
        _write_json(run_root.with_suffix(".json"), services.run_detail(run_id))
        _write_json(run_root / "artifacts.json", services.artifact_index(run_id))
        for artifact in services.artifact_index(run_id):
            relative = artifact["path"]
            content = services.read_artifact(run_id, relative)
            _write_json(run_root / "artifacts" / safe_artifact_name(relative), content)

    return {"runs": [item["run_id"] for item in demo_runs], "output": str(output)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "frontend" / "public" / "static-data",
    )
    args = parser.parse_args()
    result = build(args.output)
    print(f"Bundled {len(result['runs'])} real demo runs into {result['output']}")


if __name__ == "__main__":
    main()
