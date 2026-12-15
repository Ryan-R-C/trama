"""Helpers compartilhados da CLI (leitura de documentos do projeto)."""

from __future__ import annotations

import json
from pathlib import Path


def load_plan_document(path: Path) -> dict:
    """Lê um plano (frontmatter YAML + corpo) como dicionário.

    Aceita ``.md`` com frontmatter ou ``.json``/YAML puro.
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
