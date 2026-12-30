"""The hash of an approved document follows RN-203, in the CLI and in the hook.

SHA-256 of the content in UTF-8, with LF line endings, no spaces at the end of
the lines and exactly one newline at the end of the file.
"""

from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path
from types import ModuleType

import pytest
from trama.approvals import compute_document_hash

HOOKS = Path(__file__).resolve().parents[2] / "hooks"

ONE_NEWLINE_CASES = [b"a", b"a\n", b"a\n\n\n", b"a\r\n\r\n", b"a\n  \n\t\n"]
SAME_TEXT_CASES = [b"a\nb\n", b"a\r\nb\r\n", b"a\rb\r", b"a  \nb\t\n"]
CHANGED_CASES = [b"a  b\nc\n", b" a b\nc\n", b"a b\n\nc\n"]
CONTENT_CASES = [b"a\x0cb\n", "a\u2028b\n".encode()]
EMPTY_CASES = [b"", b"\n\n", b"  \n"]
PARITY_CASES = [
    b"line one  \r\nline two\t\r\n",
    *ONE_NEWLINE_CASES,
    *SAME_TEXT_CASES,
    b"a b\nc\n",
    *CHANGED_CASES,
    b"a\nb\n",
    *CONTENT_CASES,
    *EMPTY_CASES,
    "ação\n".encode(),
    "\ufeffa\n".encode(),
    b"\n\na\n",
]


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _hash(tmp_path: Path, data: bytes) -> str:
    doc = tmp_path / "doc.md"
    doc.write_bytes(data)
    return compute_document_hash(doc)


def _load_hook(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    monkeypatch.syspath_prepend(str(HOOKS))
    spec = importlib.util.spec_from_file_location(
        "trama_scope_guard", HOOKS / "scope_guard.py"
    )
    assert spec and spec.loader
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    return hook


def test_rn203_hash_is_sha256_of_the_normalized_text(tmp_path: Path) -> None:
    got = _hash(tmp_path, b"line one  \r\nline two\t\r\n")
    assert got == _sha(b"line one\nline two\n")


@pytest.mark.parametrize("data", ONE_NEWLINE_CASES)
def test_rn203_text_ends_with_exactly_one_newline(tmp_path: Path, data: bytes) -> None:
    assert _hash(tmp_path, data) == _sha(b"a\n")


def test_rn203_line_endings_and_trailing_spaces_do_not_count(tmp_path: Path) -> None:
    assert {_hash(tmp_path, data) for data in SAME_TEXT_CASES} == {_sha(b"a\nb\n")}


@pytest.mark.parametrize("changed", CHANGED_CASES)
def test_rn203_changes_inside_the_text_still_count(
    tmp_path: Path, changed: bytes
) -> None:
    assert _hash(tmp_path, changed) != _hash(tmp_path, b"a b\nc\n")


@pytest.mark.parametrize("data", CONTENT_CASES)
def test_rn203_only_crlf_and_cr_become_lf(tmp_path: Path, data: bytes) -> None:
    assert _hash(tmp_path, data) != _hash(tmp_path, b"a\nb\n")


@pytest.mark.parametrize("data", EMPTY_CASES)
def test_rn203_empty_document_hashes_as_one_newline(
    tmp_path: Path, data: bytes
) -> None:
    assert _hash(tmp_path, data) == _sha(b"\n")


@pytest.mark.parametrize("data", PARITY_CASES)
def test_rn203_hook_and_core_hash_agree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, data: bytes
) -> None:
    hook = _load_hook(monkeypatch)
    doc = tmp_path / "doc.md"
    doc.write_bytes(data)
    assert hook.normalize_hash(doc) == compute_document_hash(doc)
