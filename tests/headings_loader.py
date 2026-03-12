from __future__ import annotations

import json
import os
from pathlib import Path
from typing import List


def _candidate_heading_files(repo_root: Path) -> list[Path]:
    return [
        repo_root / "docs" / "extracted_headings_linux.json",
        repo_root / "extracted_headings_linux.json",
    ]


def load_headings(repo_root: Path) -> List[str]:
    for path in _candidate_heading_files(repo_root):
        if path.exists():
            raw = path.read_text(encoding="utf-8")
            payload = json.loads(raw)
            headings = payload.get("headings")
            if not isinstance(headings, list) or not all(isinstance(h, str) for h in headings):
                raise ValueError(f"Unexpected headings format in {path}")
            return headings

    tried = ", ".join(str(p) for p in _candidate_heading_files(repo_root))
    raise FileNotFoundError(f"Could not find headings JSON. Tried: {tried}")


def repo_root_from_tests_dir(tests_dir: Path) -> Path:
    # tests/ is directly under backend/
    return tests_dir.parent

