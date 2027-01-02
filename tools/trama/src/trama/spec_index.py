"""Rules index of a project that adopted Trama in place (RN-812).

The spec a project approves in adoption (``docs/spec/02-rules.md``) is an
index: a table whose rows name a rule source and its SHA-256. The approval
covers the index, and the index covers the sources, so a changed rule makes
the approval stop counting. Before RN-812 the hashes were typed by hand with
``sha256sum`` and nothing checked them.

A source is a file (``AGENTS.md``) or one section of a file
(``AGENTS.md#Rules``): the heading with that text and everything under it, up
to the next heading of the same or a higher level. Hashing a section keeps a
file list or a workflow note elsewhere in the file from touching the gate.

- A whole file hashes its bytes, as ``sha256sum`` does, so the hashes the
  adopting repositories already have stay valid.
- A section hashes its text as RN-203 normalizes a document.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from .approvals import normalize_document

DEFAULT_INDEX = "docs/spec/02-rules.md"

_ROW = re.compile(
    r"^(?P<lead>\|\s*`(?P<source>[^`]+)`\s*\|.*?`)(?P<hash>[0-9a-fA-F]{64})(?P<tail>`.*)$"
)
_HEADING = re.compile(r"^(?P<marks>#{1,6})\s+(?P<text>.+?)\s*#*\s*$")
_FENCE = re.compile(r"^\s*(```|~~~)")


class SpecIndexError(Exception):
    """The index or one of its sources cannot be read."""


@dataclass(frozen=True)
class Row:
    line: int  # 0-based line in the index
    source: str
    recorded: str


@dataclass(frozen=True)
class Result:
    row: Row
    current: str | None  # None when the source cannot be hashed
    problem: str | None

    @property
    def stale(self) -> bool:
        return self.current is not None and self.current != self.row.recorded


def parse_index(text: str) -> list[Row]:
    """Rows of the index table that name a source and a 64-hex hash."""
    rows = []
    for number, line in enumerate(text.splitlines()):
        match = _ROW.match(line.strip())
        if match:
            rows.append(Row(number, match["source"], match["hash"].lower()))
    return rows


def section_text(text: str, heading: str) -> str:
    """The section of ``text`` under the heading ``heading`` (fences ignored)."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    found: list[tuple[int, int]] = []
    fenced = False
    headings: list[tuple[int, int]] = []
    for number, line in enumerate(lines):
        if _FENCE.match(line):
            fenced = not fenced
            continue
        if fenced:
            continue
        match = _HEADING.match(line)
        if match:
            level = len(match["marks"])
            headings.append((number, level))
            if match["text"].strip() == heading.strip():
                found.append((number, level))
    if not found:
        raise SpecIndexError(f"no heading '{heading}'")
    if len(found) > 1:
        raise SpecIndexError(f"heading '{heading}' appears {len(found)} times")
    start, level = found[0]
    end = len(lines)
    for number, other in headings:
        if number > start and other <= level:
            end = number
            break
    return "\n".join(lines[start:end])


def source_hash(root: Path, source: str) -> str:
    """SHA-256 of a source (see the module docstring)."""
    path_part, _, heading = source.partition("#")
    path = (root / path_part).resolve()
    if not path.is_relative_to(root.resolve()):
        raise SpecIndexError(f"{path_part} is outside the repository")
    try:
        data = path.read_bytes()
    except FileNotFoundError as exc:
        raise SpecIndexError(f"{path_part} does not exist") from exc
    except OSError as exc:
        raise SpecIndexError(f"{path_part}: {exc}") from exc
    if not heading:
        return hashlib.sha256(data).hexdigest()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SpecIndexError(f"{path_part} is not UTF-8") from exc
    normalized = normalize_document(section_text(text, heading))
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def read_index(root: Path, index: str) -> tuple[Path, str, list[Row]]:
    path = root / index
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise SpecIndexError(f"{index} does not exist") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise SpecIndexError(f"{index}: {exc}") from exc
    rows = parse_index(text)
    if not rows:
        raise SpecIndexError(f"{index} has no row with a source and a sha256")
    return path, text, rows


def check_index(root: Path, index: str = DEFAULT_INDEX) -> list[Result]:
    """Each row with its current hash, or the reason it cannot be hashed."""
    _path, _text, rows = read_index(root, index)
    results = []
    for row in rows:
        try:
            results.append(Result(row, source_hash(root, row.source), None))
        except SpecIndexError as exc:
            results.append(Result(row, None, str(exc)))
    return results


def sync_index(root: Path, index: str = DEFAULT_INDEX) -> list[Result]:
    """Rewrite stale hashes in the index; refuses when a source has a problem."""
    path, text, _rows = read_index(root, index)
    results = check_index(root, index)
    problems = [r for r in results if r.problem]
    if problems:
        return results
    lines = text.split("\n")
    for result in results:
        if result.stale and result.current is not None:
            match = _ROW.match(lines[result.row.line].strip())
            if match is None:  # pragma: no cover - parse_index found it
                continue
            indent = lines[result.row.line][
                : len(lines[result.row.line]) - len(lines[result.row.line].lstrip())
            ]
            lines[result.row.line] = (
                indent + match["lead"] + result.current + match["tail"]
            )
    new_text = "\n".join(lines)
    if new_text != text:
        path.write_text(new_text, encoding="utf-8", newline="")
    return results
