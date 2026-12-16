"""Shared CLI helpers (reading project documents)."""

from __future__ import annotations

import json
from pathlib import Path


def load_plan_document(path: Path) -> dict:
    """Loads a plan (YAML frontmatter + body) as a dictionary.

    Accepts ``.md`` with frontmatter or plain ``.json``/YAML.
    """
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        return json.loads(text)
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            import yaml

            loaded = yaml.safe_load(parts[1])
            return loaded if isinstance(loaded, dict) else {}
    import yaml

    loaded = yaml.safe_load(text)
    return loaded if isinstance(loaded, dict) else {}
