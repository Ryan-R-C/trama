"""T-12: human approvals (RN-503).

Each approval is a JSON file in ``.trama/approvals/`` storing the
SHA-256 hash of the normalized document (RN-203: LF line endings, no spaces
at the end of the lines, exactly one newline at the end).
Document changes invalidate the approval. History stays in git;
CI runs ``verify-approvals`` and rejects PR if approval was created by bot.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path, PurePosixPath, PureWindowsPath

from trama.contracts.approval import Approval, TaskScope

APPROVALS_DIR = Path(".trama") / "approvals"

# RN-509: values of TRAMA_AGENT that do not mark an agent. Anything else
# (``1``, ``true``, ``yes``...) does. This is a layer that an ordinary agent
# respects, not the guarantee: an agent controls its own environment, and the
# guarantee comes from RN-507 (approval recorded by a GitHub event).
_AGENT_OFF_VALUES = {"", "0", "false", "no", "off"}


class AgentApprovalError(PermissionError):
    """RN-509: an agent tried to record an approval."""


def agent_marker_set() -> bool:
    """True when TRAMA_AGENT marks the current process as an agent."""
    return os.environ.get("TRAMA_AGENT", "").strip().lower() not in _AGENT_OFF_VALUES


def _approve_home_directory(root: Path) -> Path:
    """Root directory where approvals live (``<root>/.trama/approvals``)."""
    return root / APPROVALS_DIR


def _git_config_approver(root: Path) -> str:
    """Default approver: ``$TRAMA_APPROVED_BY`` > ``git config user.*``."""
    import os

    override = os.environ.get("TRAMA_APPROVED_BY", "").strip()
    if override:
        return override
    name = email = ""
    for key, var in (("user.name", "name"), ("user.email", "email")):
        try:
            result = subprocess.run(
                ["git", "-C", str(root), "config", "--get", key],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
        except (subprocess.SubprocessError, OSError):
            continue
        value = result.stdout.strip()
        if var == "name":
            name = value
        else:
            email = value
    if name and email:
        return f"{name} <{email}>"
    if name:
        return name
    if email:
        return email
    return ""


# Bot commit author patterns: their approvals don't count
BOT_AUTHOR_PATTERNS = [
    r"trama[-_ ]?ci",
    r"gitlab\[(actions|runner)\]",
    r"trama-ci@users\.noreply",
    r"actions-user",
    r"\[bot\]",
    r"noreply\.github\.com$",
]


def normalize_document(text: str) -> str:
    """``text`` as it is hashed (RN-203).

    LF line endings, no spaces at the end of the lines and exactly one newline
    at the end. ``hooks/scope_guard.py`` repeats these steps (RN-701); a parity
    test keeps the two the same.

    DEFAULT (to review):

    - D1: only CRLF and a lone CR become LF. VT, FF, FS/GS/RS, NEL, U+2028 and
      U+2029 stay as content inside a line; at the end of a line, D2 removes
      them like spaces.
    - D2: "spaces at the end of the lines" is what ``str.rstrip()`` removes.
    - D3: an empty or blank-only document becomes one newline.
    - D4: leading blank lines and a UTF-8 BOM stay as content.
    - D5: invalid UTF-8 is not handled here: the CLI and the hook both fail to
      decode it, so the document never matches and the check blocks.
    """
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return "\n".join(line.rstrip() for line in lines).rstrip("\n") + "\n"


def compute_document_hash(doc_path: Path) -> str:
    """SHA-256 of the document in UTF-8, as ``normalize_document`` leaves it.

    Raises ``UnicodeDecodeError`` when the file is not UTF-8.
    """
    text = normalize_document(doc_path.read_bytes().decode("utf-8"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def document_inside_root(root: Path, document: str) -> Path | None:
    """Path of ``document`` under ``root``, or None when it points outside.

    An approval names a repository-relative document. An absolute path (POSIX
    or Windows, with or without a drive) or one that climbs out of ``root``
    is refused, so a check never hashes a file elsewhere on the machine
    (RN-706).
    """
    if PurePosixPath(document).is_absolute() or PureWindowsPath(document).anchor:
        return None
    candidate = (root / document).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate


def _slug_doc(document: str) -> str:
    stem = Path(document).stem
    return re.sub(r"[^A-Za-z0-9_-]+", "-", stem).strip("-") or "doc"


def approval_path(root: Path, type_: str, document: str, at: str) -> Path:
    """Path .trama/approvals/<type>-<slug-doc>-<date>.json."""
    dia = at[:10]
    return root / APPROVALS_DIR / f"{type_}-{_slug_doc(document)}-{dia}.json"


def record_approval(
    root: Path,
    type: str,
    document: str,
    approved_by: str,
    origin: str,
    notes: str = "",
    at: str = "",
    task: str = "",
    scope_tasks: list[TaskScope] | None = None,
) -> Path:
    """Record a new approval calculating the current document hash.

    For plan (T-14), records task and scope files in the approval file.
    Refuses when TRAMA_AGENT marks the caller as an agent (RN-509).
    """
    if agent_marker_set():
        raise AgentApprovalError(
            "Approval denied: TRAMA_AGENT is set, and agents never approve (RN-509)."
        )

    doc_path = root / document
    timestamp = at or _dt.datetime.now(_dt.UTC).astimezone().isoformat(
        timespec="seconds"
    )
    task_id = task
    scope: list[TaskScope] = [
        s if isinstance(s, TaskScope) else TaskScope(**s) for s in (scope_tasks or [])
    ]

    if type == "plan" and doc_path.exists():
        from trama.cli_helpers import load_plan_document

        plan = load_plan_document(doc_path)
        for task_data in plan.get("tasks", []) or []:
            if isinstance(task_data, dict):
                scope.append(
                    TaskScope(
                        id=str(task_data.get("id", "")),
                        files=list(task_data.get("files", []) or []),
                    )
                )
        if scope and not task_id:
            task_id = scope[0].id

    approval = Approval(
        version=1,
        type=type,
        document=document,
        sha256=compute_document_hash(doc_path),
        approved_by=approved_by,
        at=timestamp,
        origin=origin,
        notes=notes,
        task=task_id,
        scope_tasks=scope,
    )
    path = approval_path(root, type, document, approval.at)
    path.parent.mkdir(parents=True, exist_ok=True)
    return _write_new_file(path, approval.model_dump_json(indent=2) + "\n")


def _write_new_file(path: Path, text: str) -> Path:
    """Write ``text`` to ``path`` or, if it exists, to ``<stem>-2``, ``-3``...

    RN-504: an approval is always a new file and never overwrites an old one.
    Exclusive creation keeps two approvals at the same moment apart too.
    """
    candidate = path
    n = 1
    while True:
        try:
            with candidate.open("x", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
            return candidate
        except FileExistsError:
            n += 1
            candidate = path.with_name(f"{path.stem}-{n}{path.suffix}")


def _is_bot_author(name: str, email: str) -> bool:
    """True if commit author is bot/CI (known patterns).

    Pure function: bot-created approvals don't count.
    """
    who = f"{name} {email}".lower()
    return any(re.search(p, who, re.IGNORECASE) for p in BOT_AUTHOR_PATTERNS)


def _last_commit_author(root: Path, file_rel: Path) -> tuple[str, str] | None:
    try:
        result = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "log",
                "-1",
                "--format=%an%x09%ae",
                "--",
                str(file_rel),
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
    except (subprocess.SubprocessError, OSError):
        return None
    line = result.stdout.strip()
    if not line:
        return None
    name, _, email = line.partition("\t")
    return name, email


_OLDEST = _dt.datetime.min.replace(tzinfo=_dt.UTC)


def _approval_instant(at: object) -> _dt.datetime:
    """Instant of an approval's ``at`` for ordering (RN-505).

    A naive value is read as UTC. A missing or unparsable value sorts as
    the oldest, so it never wins over a dated approval.
    """
    if not isinstance(at, str):
        return _OLDEST
    try:
        instant = _dt.datetime.fromisoformat(at)
    except ValueError:
        return _OLDEST
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=_dt.UTC)
    return instant


def latest_valid_approval(root: Path, type_: str, doc_path: Path) -> dict | None:
    """Latest approval of ``type_`` whose hash matches the document.

    Each approval is a new file; valid are those with matching hash.
    No valid approval returns None.
    """
    approvals_dir = root / APPROVALS_DIR
    if not approvals_dir.exists():
        return None
    documento_rel = doc_path.relative_to(root).as_posix()
    candidates: list[tuple[_dt.datetime, dict, Path]] = []
    for file in approvals_dir.glob(f"{type_}-*.json"):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        # Support both old Portuguese and new English field names
        if data.get("type") != type_ and data.get("tipo") != type_:
            continue
        if (
            data.get("document") != documento_rel
            and data.get("documento") != documento_rel
        ):
            continue
        candidates.append((_approval_instant(data.get("at")), data, file))
    candidates.sort(key=lambda item: item[0], reverse=True)
    for _at, data, _file in candidates:
        if data.get("sha256") == compute_document_hash(doc_path):
            return data
    return None


def verify_approvals(root: Path) -> list[str]:
    """CI verification: hash matches and commit author isn't bot.

    Returns list of problems (empty = OK).
    """
    problems: list[str] = []
    approvals_dir = root / APPROVALS_DIR
    if not approvals_dir.exists():
        return problems
    for file in sorted(approvals_dir.glob("*.json")):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
            approval = Approval(**data)
        except (OSError, ValueError) as e:
            problems.append(f"{file.name}: invalid file ({e})")
            continue
        inside = document_inside_root(root, approval.document)
        if inside is None:
            problems.append(
                f"{file.name}: document is outside the repository: {approval.document}"
            )
            continue
        doc_path = inside
        if not doc_path.exists():
            problems.append(f"{file.name}: missing document: {approval.document}")
            continue
        if compute_document_hash(doc_path) != approval.sha256:
            problems.append(
                f"{file.name}: hash mismatch with {approval.document} "
                "(document changed after approval)"
            )
        author = _last_commit_author(root, file.relative_to(root))
        if author and _is_bot_author(*author):
            name, email = author
            problems.append(
                f"{file.name}: created by bot commit ({name} <{email}>); "
                "approval must be recorded by human"
            )
    return problems
