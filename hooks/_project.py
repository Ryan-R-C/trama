"""Project folder shared by the plugin's guards (RN-911, plan section 3.6).

Standard library only (RN-701). The session folder comes from
``CLAUDE_PROJECT_DIR``, then the ``cwd`` of the hook input, then the current
folder. The project folder is that folder or its nearest ancestor that has
``.trama/``. A guard does nothing outside a Trama project, so the plugin does
not get in the way of other repositories; inside one, it keeps failing closed
(RN-706).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def session_dir(payload: dict[str, Any] | None) -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR", "")
    if env:
        return Path(env)
    cwd = (payload or {}).get("cwd")
    if isinstance(cwd, str) and cwd:
        return Path(cwd)
    return Path.cwd()


def find_project_root(start: Path) -> Path | None:
    start = Path(os.path.realpath(start))
    for folder in (start, *start.parents):
        if (folder / ".trama").is_dir():
            return folder
    return None


def real_path(path: str) -> Path:
    """The path with symlinks and ``..`` resolved, so it can be compared."""
    return Path(os.path.realpath(path))


def project_root(
    payload: dict[str, Any] | None, target: str | None = None
) -> Path | None:
    """The Trama project folder for this hook call, or None outside one.

    When the tool acts on a file, the project that holds the file wins, so a
    session opened in a parent folder still gets the guards; otherwise the
    session folder decides.
    """
    if target:
        root = find_project_root(real_path(target).parent)
        if root is not None:
            return root
    return find_project_root(session_dir(payload))
