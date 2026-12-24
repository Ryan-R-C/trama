"""T-50: the plugin declaration in a scaffold's ``.claude/settings.json`` (RN-909).

With it, cloning the scaffold and trusting the folder offers the plugin with
no command. ``trama init`` writes it, and ``trama adopt`` (T-30) is meant to
call :func:`declare_plugin` too.

The merge only adds what is missing: permissions, the sandbox and every other
key stay as they are, and a choice already in the file (another marketplace
source or ref, a disabled plugin) is kept and reported.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

MARKETPLACE_NAME = "trama"
MARKETPLACE_REPO = "Ryan-R-C/trama"
PLUGIN_ID = "trama-agent@trama"
# No release tag exists yet, so the marketplace follows the default branch. The
# owner sets the tag name here once it is created.
MARKETPLACE_REF: str | None = None


class SettingsError(ValueError):
    """The settings file cannot be read or has an unexpected shape (RN-706)."""


def declaration() -> dict[str, Any]:
    """The two settings keys that offer the plugin."""
    source = {"source": "github", "repo": MARKETPLACE_REPO}
    if MARKETPLACE_REF is not None:
        source["ref"] = MARKETPLACE_REF
    return {
        "extraKnownMarketplaces": {MARKETPLACE_NAME: {"source": source}},
        "enabledPlugins": {PLUGIN_ID: True},
    }


def check_settings(settings_path: Path) -> None:
    """Raise :class:`SettingsError` if the declaration could not be merged."""
    _merge(Path(settings_path))


def declare_plugin(settings_path: Path) -> list[str]:
    """Add the missing declaration keys to ``settings_path``; return warnings."""
    path = Path(settings_path)
    settings, changed, warnings = _merge(path)
    if changed:
        path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(settings, indent=2, ensure_ascii=False) + "\n"
        path.write_text(text, encoding="utf-8")
    return warnings


def _merge(path: Path) -> tuple[dict[str, Any], bool, list[str]]:
    """The settings with the declaration, whether they changed, and warnings."""
    settings = _load(path)
    wanted = declaration()
    changed = False
    warnings: list[str] = []

    marketplaces = _object(settings, "extraKnownMarketplaces", path)
    entry = wanted["extraKnownMarketplaces"][MARKETPLACE_NAME]
    if MARKETPLACE_NAME not in marketplaces:
        marketplaces[MARKETPLACE_NAME] = entry
        changed = True
    else:
        current = _object(marketplaces, MARKETPLACE_NAME, path)
        if _object(current, "source", path) != entry["source"]:
            warnings.append(
                f"{path}: kept the existing marketplace '{MARKETPLACE_NAME}', "
                f"whose source is not {json.dumps(entry['source'])}"
            )

    plugins = _object(settings, "enabledPlugins", path)
    if PLUGIN_ID not in plugins:
        plugins[PLUGIN_ID] = True
        changed = True
    elif plugins[PLUGIN_ID] is False:
        warnings.append(f"{path}: {PLUGIN_ID} is disabled here; left it disabled")
    elif plugins[PLUGIN_ID] is not True:
        raise SettingsError(f"{path}: enabledPlugins.{PLUGIN_ID} must be true or false")

    return settings, changed, warnings


def _load(path: Path) -> dict[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError) as exc:
        raise SettingsError(f"{path}: cannot read the settings: {exc}") from exc
    try:
        settings = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SettingsError(f"{path}: not valid JSON: {exc}") from exc
    if not isinstance(settings, dict):
        raise SettingsError(f"{path}: the settings must be a JSON object")
    return settings


def _object(parent: dict[str, Any], key: str, path: Path) -> dict[str, Any]:
    """``parent[key]`` as an object, added empty when missing."""
    value = parent.setdefault(key, {})
    if not isinstance(value, dict):
        raise SettingsError(f"{path}: '{key}' must be a JSON object")
    return value
