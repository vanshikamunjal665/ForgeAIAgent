"""Copy the built frontend into the repository root for a no-build Static Space.

Hugging Face Static Spaces serve repository files directly at no cost; the
optional build step requires credits. Committing the output avoids that cost.
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def publish(dist: Path, output: Path) -> list[str]:
    if not (dist / "index.html").is_file():
        raise FileNotFoundError("Run npm run build in frontend/ first")

    output.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    for item in sorted(dist.iterdir()):
        destination = output / item.name
        if item.is_dir():
            shutil.copytree(item, destination, dirs_exist_ok=True)
        else:
            shutil.copy2(item, destination)
        copied.append(item.name)
    return copied


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=PROJECT_ROOT / "frontend" / "dist")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT)
    args = parser.parse_args()
    copied = publish(args.dist, args.output)
    print(f"Published {', '.join(copied)} to {args.output}")


if __name__ == "__main__":
    main()
