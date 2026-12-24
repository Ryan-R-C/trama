"""T-50: the plugin declaration in a scaffold's ``.claude/settings.json`` (RN-909).

With it, cloning the scaffold and trusting the folder offers the plugin with
no command. ``trama init`` writes it, and ``trama adopt`` (T-30) is meant to
call :func:`declare_plugin` too.

The merge only adds what is missing: permissions, the sandbox and every other
key stay as they are, and a choice already in the file (another marketplace
source or ref, a disabled plugin) is kept and reported.
It never follows a symbolic link, checks everything before it writes, and
replaces the file in one step, so a failed write keeps the old settings.
"""

from __future__ import annotations

import json
import os
import stat
import tempfile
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
    _plan(Path(settings_path))


def declare_plugin(settings_path: Path) -> list[str]:
    """Add the missing declaration keys to ``settings_path``; return warnings."""
    path = Path(settings_path)
    data, warnings = _plan(path)
    if data is not None:
        _write(path, data)
    return warnings


def _plan(path: Path) -> tuple[bytes | None, list[str]]:
    """The new file contents (``None`` when nothing changes) and the warnings.

    Everything that could stop the write is checked here, before any write.
    """
    for part in (path.parent, path):
        if part.is_symlink():
            raise SettingsError(f"{part}: is a symbolic link; it is not followed")
    settings, changed, warnings = _merge(path)
    if not changed:
        return None, warnings
    if path.exists() and not os.access(path, os.W_OK):
        raise SettingsError(f"{path}: the settings file is not writable")
    text = json.dumps(settings, indent=2, ensure_ascii=False) + "\n"
    try:
        return text.encode("utf-8"), warnings
    except UnicodeEncodeError as exc:
        raise SettingsError(f"{path}: cannot write the settings back: {exc}") from exc


def _write(path: Path, data: bytes) -> None:
    """Replace ``path`` in one step, so a failed write keeps the old file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        mode = stat.S_IMODE(path.stat().st_mode)
    else:
        umask = os.umask(0)
        os.umask(umask)
        mode = 0o666 & ~umask
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.chmod(temp, mode)
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise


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
        current = marketplaces[MARKETPLACE_NAME]
        if not isinstance(current, dict):
            raise SettingsError(f"{path}: '{MARKETPLACE_NAME}' must be a JSON object")
        source = current.get("source")
        if source is not None and not isinstance(source, dict):
            raise SettingsError(f"{path}: 'source' must be a JSON object")
        if source != entry["source"]:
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
        # utf-8-sig: some Windows editors start the file with a BOM.
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError) as exc:
        raise SettingsError(f"{path}: cannot read the settings: {exc}") from exc
    try:
        settings = json.loads(text)
    except (ValueError, RecursionError) as exc:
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
