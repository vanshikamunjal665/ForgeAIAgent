"""The no-build Space publisher copies built files without deleting user data."""

from __future__ import annotations

import importlib.util
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_publisher():
    path = PROJECT_ROOT / "scripts" / "publish_static_space.py"
    spec = importlib.util.spec_from_file_location("publish_static_space", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_publish_copies_built_site_and_keeps_existing_files(tmp_path: Path) -> None:
    publisher = _load_publisher()
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<div id=\"root\"></div>", encoding="utf-8")
    (dist / "assets" / "app.js").write_text("console.log('real build')", encoding="utf-8")

    output = tmp_path / "space"
    output.mkdir()
    (output / "KEEP.md").write_text("do not delete", encoding="utf-8")

    copied = publisher.publish(dist, output)

    assert "index.html" in copied
    assert "assets" in copied
    assert (output / "KEEP.md").read_text(encoding="utf-8") == "do not delete"
    assert (output / "assets" / "app.js").read_text(encoding="utf-8") == "console.log('real build')"
