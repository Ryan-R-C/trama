"""Task tests for T-12 completeness: `trama approvals status` + git-config approver."""

from __future__ import annotations

from pathlib import Path

from click.testing import CliRunner
from trama.approvals import _approve_home_directory, _git_config_approver
from trama.cli import main

DOC_REL = "docs/spec/00-briefing.md"


def _write_doc(root: Path, content: str) -> Path:
    doc = root / DOC_REL
    doc.parent.mkdir(parents=True, exist_ok=True)
    doc.write_text(content, encoding="utf-8")
    return doc


def test_approvals_status_reports_valid_and_missing(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    _write_doc(tmp_path, "# briefing\n")
    runner = CliRunner()
    result = runner.invoke(
        main,
        ["approve", "spec", DOC_REL, "--by", "Ryan <r@exemplo.com>"],
    )
    assert result.exit_code == 0

    result = runner.invoke(main, ["approvals", "status", "spec"])
    assert result.exit_code == 0
    assert "válida" in result.output.lower()

    # Edita o documento → aprovação inválida.
    _write_doc(tmp_path, "# briefing alterado\n")
    result = runner.invoke(main, ["approvals", "status", "spec"])
    assert result.exit_code == 0
    assert "inválida" in result.output.lower()


def test_approvals_status_missing_file(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    result = runner.invoke(main, ["approvals", "status", "spec"])
    assert result.exit_code == 0
    assert "nenhuma" in result.output.lower()


def test_git_config_approver_reads_env_override(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("TRAMA_APPROVED_BY", "Ana <ana@exemplo.com>")
    assert _git_config_approver(tmp_path) == "Ana <ana@exemplo.com>"


def test_approve_home_directory_from_root(tmp_path: Path) -> None:
    home = _approve_home_directory(tmp_path)
    assert str(tmp_path) in str(home)
