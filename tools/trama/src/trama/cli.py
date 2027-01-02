"""CLI for Trama tools."""

import datetime
import json
import re
import sys
from pathlib import Path
from typing import Literal

import click
import yaml
from pydantic import ValidationError

from . import __version__
from .contracts.approval import Approval
from .contracts.board import Board
from .contracts.plan import Plan
from .contracts.spec import Spec

CONTRACTS = {
    "approval": Approval,
    "board": Board,
    "plan": Plan,
    "spec": Spec,
}


@click.group()
@click.version_option(__version__, prog_name="trama", message="%(prog)s %(version)s")
def main():
    """Trama CLI tools."""


def _validate_file(doc_type: str, file_path: str) -> bool:
    """Check one document, print its ✅/❌ line and say whether it passed."""
    path = Path(file_path)

    def fail(reason: str) -> Literal[False]:
        click.echo(f"❌ {file_path} invalid {doc_type}: {reason}", err=True)
        return False

    try:
        text = path.read_text(encoding="utf-8")
        if path.suffix in [".yaml", ".yml"]:
            data = yaml.safe_load(text)
        elif text.lstrip().startswith("---"):
            # Plan in Markdown: contract lives in YAML frontmatter (T-06).
            fm = text.lstrip().split("---", 2)[1]
            data = yaml.safe_load(fm)
        elif path.suffix == ".md":
            return fail("no YAML frontmatter (the file must start with '---')")
        else:
            try:
                data = json.loads(text)
            except ValueError as e:
                return fail(f"not valid JSON ({e})")

        if not isinstance(data, dict):
            return fail(f"the document must hold a mapping, got {type(data).__name__}")
        CONTRACTS[doc_type](**data)
        click.echo(f"✅ {file_path} is valid {doc_type}.")
        return True
    except ValidationError as e:
        return fail(str(e))
    except Exception as e:  # noqa: BLE001
        click.echo(
            f"❌ An unexpected error occurred while validating {file_path}: {e}",
            err=True,
        )
        return False


@main.command()
@click.argument("doc_type", type=click.Choice(list(CONTRACTS.keys())))
@click.argument(
    "file_paths", nargs=-1, required=True, type=click.Path(exists=True, dir_okay=False)
)
def validate(doc_type: str, file_paths: tuple[str, ...]) -> None:
    """Validate Spec, Approval, Board or Plan documents."""
    # A list, so every file is checked and reported even after a failure.
    results = [_validate_file(doc_type, file_path) for file_path in file_paths]
    if not all(results):
        sys.exit(1)


@main.command("gen-schemas")
def gen_schemas_cmd():
    """Regenerate the JSON Schemas of contracts in src/trama/schemas/."""
    from trama.schemas_gen import generate_schemas

    for path in generate_schemas():
        click.echo(f"✅ schema written: {path}")


# --- T-11: plan -----------------------------------------------------------


@main.group("plan")
def plan_cmd():
    """Task plans (docs/plans/)."""


@plan_cmd.command("new")
@click.option(
    "--spec",
    "spec_path",
    required=True,
    type=click.Path(exists=True, dir_okay=False),
    help="Approved spec (JSON) to generate plan from",
)
@click.option("--title", "title", default="", help="Plan title")
@click.option(
    "--plans-dir", default="docs/plans", type=click.Path(), help="Plans directory"
)
def plan_new(spec_path, title, plans_dir):
    """Generate a valid plan from an approved spec (T-11)."""
    from trama.plans import create_plan, write_plan_file

    try:
        spec = Spec.model_validate_json(Path(spec_path).read_text(encoding="utf-8"))
    except (ValidationError, ValueError) as exc:
        click.echo(f"❌ Invalid spec {spec_path}: {exc}", err=True)
        sys.exit(1)
    plans = Path(plans_dir)
    from trama.params import ParamsError, load_params

    try:
        max_files = load_params(Path.cwd())["MAX_FILES_PER_TASK"]
    except ParamsError as error:
        click.echo(f"❌ {error}", err=True)
        sys.exit(1)
    plan = create_plan(spec, plans_dir=plans, title=title, max_files_per_task=max_files)
    path = write_plan_file(plan, plans_dir=plans)
    click.echo(f"✅ plan created: {path}")
    click.echo(f"   {len(plan.tasks)} tasks, RN: {', '.join(plan.rn)}")


# --- T-31: trama doctor ---------------------------------------------------


@main.command("doctor")
@click.option(
    "--root",
    "root_path",
    default=".",
    type=click.Path(exists=True, file_okay=False),
    help="Project root",
)
def doctor_cmd(root_path):
    """Check what this project needs for Trama to work; exit 1 on a failure."""
    from trama.doctor import run_doctor

    marks = {"ok": "✅", "warn": "⚠️ ", "fail": "❌"}
    findings = run_doctor(Path(root_path))
    for finding in findings:
        click.echo(f"{marks[finding.level]} {finding.topic}: {finding.message}")
    if any(f.level == "fail" for f in findings):
        sys.exit(1)


# --- RN-812: rules index of an adoption in place --------------------------


@main.group("spec")
def spec_cmd():
    """Rules index of an adoption in place (docs/spec/02-rules.md, RN-812)."""


_INDEX_OPTIONS = [
    click.option(
        "--root",
        "root_path",
        default=".",
        type=click.Path(exists=True, file_okay=False),
        help="Repository root",
    ),
    click.option(
        "--index",
        "index",
        default="docs/spec/02-rules.md",
        help="Index file, relative to the root",
    ),
]


def _index_options(func):
    for option in reversed(_INDEX_OPTIONS):
        func = option(func)
    return func


def _print_results(results) -> None:
    for result in results:
        if result.problem:
            click.echo(f"❌ {result.row.source}: {result.problem}")
        elif result.stale:
            click.echo(
                f"⚠️  {result.row.source}: changed (index {result.row.recorded[:12]}…, now {result.current[:12]}…)"
            )
        else:
            click.echo(f"✅ {result.row.source}")


@spec_cmd.command("check")
@_index_options
def spec_check(root_path, index):
    """Fail when a rule source changed and the index still has its old hash."""
    from trama.spec_index import SpecIndexError, check_index

    try:
        results = check_index(Path(root_path), index)
    except SpecIndexError as exc:
        click.echo(f"❌ {exc}", err=True)
        sys.exit(1)
    _print_results(results)
    if any(r.problem or r.stale for r in results):
        click.echo(
            f"The index no longer matches its sources. Run `trama spec sync --index {index}` "
            "in a commit of its own; the owner approves the spec again after it.",
            err=True,
        )
        sys.exit(1)


@spec_cmd.command("sync")
@_index_options
def spec_sync(root_path, index):
    """Write the current hash of every source into the index."""
    from trama.spec_index import SpecIndexError, sync_index

    try:
        results = sync_index(Path(root_path), index)
    except SpecIndexError as exc:
        click.echo(f"❌ {exc}", err=True)
        sys.exit(1)
    _print_results(results)
    if any(r.problem for r in results):
        click.echo("Nothing was written: fix the sources above first.", err=True)
        sys.exit(1)
    changed = sum(1 for r in results if r.stale)
    if changed:
        click.echo(
            f"Updated {changed} hash(es) in {index}. The spec approval stops counting "
            f"until the owner runs `trama approve spec {index}`."
        )
    else:
        click.echo(f"{index} already matches its sources.")


# --- T-12: approvals ------------------------------------------------------


@main.group("approvals")
def approvals_cmd():
    """Approval status (source for what skills inject via `!`)."""


@approvals_cmd.command("status")
@click.argument("type", type=click.Choice(["spec", "plan", "pr"]))
@click.option(
    "--root",
    "root_path",
    default=".",
    type=click.Path(exists=True),
    help="Repository root",
)
def approvals_status(type, root_path):
    """Status of latest approval of TYPE: valid, invalid, or none."""
    import json

    from trama.approvals import (
        APPROVALS_DIR,
        _approval_instant,
        compute_document_hash,
    )

    root = Path(root_path)
    approvals_dir = root / APPROVALS_DIR
    if not approvals_dir.exists():
        click.echo("no approvals registered")
        return
    # RN-505: the latest by instant, not by the text of `at`.
    candidates: list[tuple[datetime.datetime, dict]] = []
    for file in approvals_dir.glob(f"{type}-*.json"):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        # Support both old Portuguese and new English field names
        if data.get("type") == type or data.get("tipo") == type:
            candidates.append((_approval_instant(data.get("at")), data))
    if not candidates:
        click.echo("no approvals registered")
        return
    candidates.sort(key=lambda item: item[0], reverse=True)
    _at, data = candidates[0]
    document = data.get("document") or data.get("documento") or ""
    if not document:
        # RN-706: fail closed instead of hashing the repository root.
        click.echo("invalid — the latest approval names no document")
        return
    doc_path = root / document
    if not doc_path.is_file():
        click.echo(f"invalid — {document} is missing")
    elif compute_document_hash(doc_path) != data.get("sha256"):
        click.echo(f"invalid — {document} changed after approval")
    else:
        approver = data.get("approved_by") or data.get("aprovado_por") or ""
        click.echo(f"valid — {document} approved by {approver}")


@main.command("approve")
@click.argument("type", type=click.Choice(["spec", "plan", "pr"]))
@click.argument("document", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "--by",
    "approved_by",
    default="",
    help="Approver name and email (default: git config)",
)
@click.option(
    "--origin",
    "origin",
    default="local",
    type=click.Choice(["local", "github-label", "runner"]),
    help="Approval origin",
)
@click.option("--note", "notes", default="", help="Notes")
def approve_cmd(type, document, approved_by, origin, notes):
    """Record a human approval (T-12, RN-503)."""
    from trama.approvals import (
        _git_config_approver,
        agent_marker_set,
        document_inside_root,
        record_approval,
    )

    if agent_marker_set():
        click.echo(
            "❌ Approval denied: TRAMA_AGENT is set. Use 'trama verify-approvals' instead.",
            err=True,
        )
        sys.exit(1)

    doc_path = Path(document).resolve()
    root = Path.cwd()
    try:
        rel = doc_path.relative_to(root.resolve()).as_posix()
    except ValueError:
        rel = ""
    if not rel or document_inside_root(root, rel) is None:
        click.echo(
            f"❌ {document} is outside the repository: run trama approve from "
            "the repository root on a document inside it",
            err=True,
        )
        sys.exit(1)
    approved_by = approved_by or _git_config_approver(root)
    if not approved_by:
        click.echo(
            "❌ Unknown approver: pass --by or configure git user.name/user.email",
            err=True,
        )
        sys.exit(1)
    path = record_approval(
        root=root,
        type=type,
        document=rel,
        approved_by=approved_by,
        origin=origin,
        notes=notes,
    )
    click.echo(f"✅ approval recorded: {path}")


@main.command("verify-approvals")
@click.option(
    "--root",
    "root_path",
    default=".",
    type=click.Path(exists=True),
    help="Repository root",
)
def verify_approvals_cmd(root_path):
    """Check approvals: hash matches and commit author isn't bot (T-12)."""
    from trama.approvals import verify_approvals

    problems = verify_approvals(Path(root_path))
    if problems:
        for problem in problems:
            click.echo(f"❌ {problem}", err=True)
        sys.exit(1)
    click.echo("✅ all approvals valid")


# --- T-13: board ----------------------------------------------------------


@main.group("board")
def board_cmd():
    """Kanban board (.trama/board.json) — only move via here (T-13)."""


@board_cmd.command("init")
@click.option(
    "--path",
    "board_path",
    default=".trama/board.json",
    type=click.Path(dir_okay=False),
    help="Board path",
)
def board_init(board_path):
    """Create initial board with the 7 columns."""
    from trama.board import init_board

    path = Path(board_path)
    init_board(path)
    click.echo(f"✅ initial board created: {path}")


@board_cmd.command("show")
@click.option(
    "--path",
    "board_path",
    default=".trama/board.json",
    type=click.Path(exists=True, dir_okay=False),
)
def board_show(board_path):
    """Show the board by column."""
    from trama.board import load_board

    try:
        board = load_board(Path(board_path))
    except (ValidationError, ValueError) as exc:
        click.echo(f"❌ Invalid board {board_path}: {exc}", err=True)
        sys.exit(1)
    for col in board.columns:
        cards = [c for c in board.cards if c.column == col]
        click.echo(f"\n{col} ({len(cards)})")
        for card in cards:
            click.echo(f"  [{card.id}] {card.title}")


@board_cmd.command("move")
@click.argument("card_id")
@click.argument("to")
@click.option(
    "--path",
    "board_path",
    default=".trama/board.json",
    type=click.Path(exists=True, dir_okay=False),
)
def board_move(card_id, to, board_path):
    """Move a card one step forward (checks the table)."""
    from trama.board import BoardError, move_card

    try:
        card = move_card(Path(board_path), card_id, to)
    except BoardError as e:
        click.echo(f"❌ {e}", err=True)
        sys.exit(1)
    except (ValidationError, ValueError) as exc:
        click.echo(f"❌ Invalid board {board_path}: {exc}", err=True)
        sys.exit(1)
    click.echo(f"✅ {card.id} → {card.column}")


@board_cmd.command("add")
@click.option("--title", "title", required=True, help="Card title")
@click.option(
    "--plan",
    "plan",
    required=True,
    type=click.Path(exists=True, dir_okay=False),
    help="Plan path",
)
@click.option(
    "--path",
    "board_path",
    default=".trama/board.json",
    type=click.Path(exists=True, dir_okay=False),
)
def board_add(title, plan, board_path):
    """Create a card (one per task when building the plan)."""
    from trama.board import create_card

    try:
        card = create_card(Path(board_path), title=title, plan=plan)
    except (ValidationError, ValueError) as exc:
        click.echo(f"❌ Invalid board {board_path}: {exc}", err=True)
        sys.exit(1)
    click.echo(f"✅ card created: {card.id} (Ideas) — {card.title}")


@main.command()
@click.option("--briefing", required=True, help="Path to briefing markdown file")
@click.option("--dest", default="src/my_app", help="Output directory")
def init_cmd(briefing, dest):
    """Create a product scaffold from a briefing.

    Flow:
    1. Copy the briefing, unchanged, to docs/spec/00-briefing.md
    2. Create the Kanban board
    3. Declare the Trama plugin in .claude/settings.json

    The spec comes from the trama-agent:interview and trama-agent:rules skills, and
    the plan from trama-agent:plan; nothing here invents objectives or rules.
    """
    from trama.init_project import init_project
    from trama.plugin_declaration import SettingsError

    try:
        result = init_project(Path(dest), Path(briefing).resolve())
    except SettingsError as exc:
        click.echo(f"❌ {exc}", err=True)
        sys.exit(1)
    click.echo(f"✅ project created in: {dest}")
    click.echo(f"   briefing: {result.briefing_path}")
    click.echo(f"   board: {result.board_path}")
    click.echo(f"   settings: {result.settings_path}")
    for warning in result.warnings:
        click.echo(f"⚠️  {warning}")
    click.echo("\nNext steps:")
    click.echo(f"  $ cd {dest}")
    click.echo(
        "  /trama-agent:interview, then /trama-agent:rules and /trama-agent:plan"
    )


# Keep alias for compatibility
init = init_cmd


# --- T-21: task -----------------------------------------------------------


def _load_plan(plan_path):
    """Read a plan in the T-06 format (.md with frontmatter) or plain JSON/YAML.

    Exits 1 with a message when the file is not a valid plan.
    """
    import yaml
    from pydantic import ValidationError

    from trama.cli_helpers import load_plan_document
    from trama.contracts.plan import Plan

    try:
        return Plan.model_validate(load_plan_document(Path(plan_path)))
    except (ValidationError, ValueError, yaml.YAMLError) as exc:
        click.echo(f"❌ Invalid plan {plan_path}: {exc}", err=True)
        sys.exit(1)


@main.group("task")
def task_cmd():
    """Show and manage task status (T-21)."""


@task_cmd.command("show")
@click.argument("task_id")
@click.option(
    "--plan",
    "plan_path",
    required=True,
    type=click.Path(exists=True, dir_okay=False),
    help="Path to plan file",
)
@click.option(
    "--board",
    "board_path",
    default=".trama/board.json",
    type=click.Path(dir_okay=False),
)
def task_show(task_id, plan_path, board_path):
    """Show the status of a task by ID."""
    from trama.implementar import show_task_status

    plan = _load_plan(plan_path)
    board_file = Path(board_path)
    result = show_task_status(
        task_id, plan, board_file if board_file.exists() else None
    )

    if not result.get("found"):
        click.echo(f"❌ {result.get('error')}", err=True)
        sys.exit(1)

    click.echo(f"[{result['id']}] {result['title']}")
    click.echo(f"  Layer: {result['layer']}")
    click.echo(f"  Status: {result['status']}")
    click.echo(f"  Files: {', '.join(result['files'])}")
    if result.get("acceptance"):
        click.echo(f"  Acceptance: {'; '.join(result['acceptance'])}")
    if result.get("tests"):
        click.echo(f"  Tests: {', '.join(result['tests'])}")


@task_cmd.command("list")
@click.option(
    "--plan",
    "plan_path",
    required=True,
    type=click.Path(exists=True, dir_okay=False),
    help="Path to plan file",
)
@click.option(
    "--board",
    "board_path",
    default=".trama/board.json",
    type=click.Path(dir_okay=False),
)
def task_list(plan_path, board_path):
    """List all tasks in a plan with their status."""
    from trama.implementar import show_task_status

    plan = _load_plan(plan_path)
    board_file = Path(board_path)

    for task in plan.tasks:
        result = show_task_status(
            task.id, plan, board_file if board_file.exists() else None
        )
        status = result.get("status", "unknown")
        click.echo(f"[{task.id}] {task.title} — {status}")


# --- T-31: portable scope guard -------------------------------------------


@main.group("scope")
def scope_cmd():
    """Task scope of the app's changes (RN-708)."""


def _printable(text: str) -> str:
    """Escape newlines, control characters and bytes that are not UTF-8."""
    return "".join(c if c.isprintable() else repr(c)[1:-1] for c in text)


@scope_cmd.command("check")
@click.option("--staged", is_flag=True, help="Check what the next commit changes")
@click.option(
    "--base",
    metavar="REF",
    help="Check the app's commits since the merge base with REF (CI)",
)
@click.option(
    "--branch",
    metavar="NAME",
    help="With --base: branch that names the task (default: the app's)",
)
@click.option(
    "--project",
    "project_path",
    default=None,
    type=click.Path(),
    help="Scaffold root (default: nearest folder above with .trama/)",
)
def scope_check(staged, base, branch, project_path):
    """Refuse app changes outside the branch's task (RN-702, RN-708)."""
    if staged == (base is not None):
        raise click.UsageError("Pass exactly one of '--staged' or '--base <ref>'.")
    if branch is not None and (staged or not branch):
        raise click.UsageError("'--branch' takes a branch name and needs '--base'.")
    from trama.scope import ScopeError, check_range, check_staged, find_project

    try:
        cwd = Path.cwd()
        if project_path is None:
            project = find_project(cwd)
        else:
            project = Path(project_path).resolve()
            if not (project / ".trama").is_dir():
                raise ScopeError(f"no Trama project (.trama/) in {project}")
        if base is None:
            result = check_staged(project, cwd)
        else:
            result = check_range(project, cwd, base, branch)
    except ScopeError as exc:
        click.echo(_printable(f"❌ Scope check: {exc}"), err=True)
        sys.exit(1)
    except Exception as exc:  # noqa: BLE001  # cannot decide, refuses (RN-706)
        click.echo(_printable(f"❌ Scope check: unexpected error: {exc}"), err=True)
        sys.exit(1)

    if not result.paths:
        empty = "nothing staged" if base is None else f"no app changes since {base}"
        click.echo(_printable(f"✅ {empty}"))
        return
    if not result.rejected:
        count = len(result.paths)
        what = (
            f"{count} staged file(s)"
            if base is None
            else f"{count} file(s) changed since {base}"
        )
        click.echo(_printable(f"✅ {what} in scope of {result.task}"))
        return
    click.echo(f"❌ Scope check: files outside task {result.task}:", err=True)
    for path in result.rejected:
        click.echo(_printable(f"  - {path}"), err=True)
    click.echo("Allowed by the approved plan:", err=True)
    for glob in result.allowed:
        click.echo(_printable(f"  - {glob}"), err=True)
    click.echo(
        "For another file, make an adjustment plan and have a human approve it "
        "(RN-604).",
        err=True,
    )
    sys.exit(1)


# --- T-22: implement ------------------------------------------------------


@main.group("implement")
def implement_cmd():
    """Implementation status of the plan's tasks (T-22).

    The code itself is written by the trama-agent:implement skill, tests first.
    """


@implement_cmd.command("status")
@click.option(
    "--plan",
    "plan_path",
    required=True,
    type=click.Path(exists=True, dir_okay=False),
    help="Path to plan file",
)
@click.option(
    "--project-root",
    "root",
    default=".",
    type=click.Path(),
    help="Scaffold root; the status comes from its .trama/board.json",
)
def implement_status(plan_path, root):
    """Show implementation status of all tasks in a plan.

    Each task's status is its column on the board; a task without a card,
    or a project without a board, is pending.
    """
    from trama.implementar import show_task_status

    plan = _load_plan(plan_path)
    board_file = Path(root) / ".trama" / "board.json"

    click.echo(f"Implementation status for plan: {plan.title}")
    click.echo("=" * 50)

    for task in plan.tasks:
        result = show_task_status(
            task.id, plan, board_file if board_file.exists() else None
        )
        status = result.get("status", "unknown")
        files = result.get("files", [])
        file_status = f" ({len(files)} files)" if files else " (no files)"
        click.echo(f"  [{task.id}] {task.title} — {status}{file_status}")


# --- T-23: review ---------------------------------------------------------


@main.group("review")
def review_cmd():
    """Code review for task branches (T-23)."""


@review_cmd.command("diff")
@click.argument("task_id")
@click.option("--root", "root", default=".", type=click.Path(), help="Scaffold root")
def review_diff_cmd(task_id, root):
    """Print the diff of the task's branch for the reviewers (RN-606, RN-706)."""
    from trama.revisar import ReviewInputError, task_diff

    try:
        click.echo(task_diff(task_id, Path(root)), nl=False)
    except ReviewInputError as exc:
        click.echo(f"❌ {exc}. Nothing to review.", err=True)
        sys.exit(1)


@review_cmd.command("check")
@click.argument("task_id")
@click.option("--root", "root", default=".", type=click.Path(), help="Scaffold root")
def review_check(task_id, root):
    """Exit 0 only if docs/reviews/<ID>.md approves the task with no open block.

    The report must also list the security reviewer and give a result for
    each of the ten security checklist items (RN-606, RN-607).
    """
    from trama.revisar import review_verdict

    ok, reason = review_verdict(task_id, Path(root))
    if not ok:
        click.echo(f"❌ {task_id} cannot be published: {reason}", err=True)
        sys.exit(1)
    click.echo(f"✅ {task_id}: {reason}")


@review_cmd.command("show")
@click.argument("task_id")
@click.option("--root", "root", default=".", type=click.Path(), help="Repository root")
def review_show(task_id, root):
    """Show the review report for a task."""
    root = Path(root)
    report_path = root / "docs" / "reviews" / f"{task_id}.md"

    if not report_path.exists():
        click.echo(f"❌ No review found for {task_id}", err=True)
        click.echo(f"   Run the trama-agent:review skill for {task_id}", err=True)
        sys.exit(1)

    content = report_path.read_text(encoding="utf-8")
    click.echo(content)


# --- T-24: agent ------------------------------------------------------------

# RN-509: an agent never approves. Agents started here never get an approval
# skill, whatever its spelling, and they run with TRAMA_AGENT=1 so
# `trama approve` refuses them. TRAMA_AGENT is a layer an ordinary agent
# respects, not the guarantee, which comes from RN-507.
# A segment of a skill name that starts with one of these prefixes names the
# approval skill (``approve``, ``approver``, ``approvals``, ``aprova``...).
# Only names listed in _NOT_APPROVAL_SEGMENTS, which exist and do something
# else, are let through, so an unknown variant is refused (fail closed).
_APPROVAL_PREFIXES = ("aprov", "approv")
_NOT_APPROVAL_SEGMENTS = frozenset({"aprovisionar"})


def _is_approval_skill(skill_name: str) -> bool:
    """True when any skill in the list names an approval skill.

    The list is split on commas and spaces, and each item on ``-``, ``:``,
    ``/`` and ``.`` (``/trama-agent:approve``, ``trama.approve``); the skill
    is refused when any segment starts with an approval prefix and is not a
    known other name.
    """
    items = re.split(r"[,\s]+", skill_name.lower().replace("_", "-"))
    return any(
        segment.startswith(_APPROVAL_PREFIXES) and segment not in _NOT_APPROVAL_SEGMENTS
        for item in items
        for segment in re.split(r"[-:/.]", item)
    )


def _refuse_approval_skill(command: str, skill_name: str) -> None:
    if _is_approval_skill(skill_name):
        click.echo(
            f"❌ Agent {command} denied: approval skills are for humans only (RN-509).",
            err=True,
        )
        sys.exit(1)


def _agent_env() -> dict[str, str]:
    import os

    env = os.environ.copy()
    env["TRAMA_AGENT"] = "1"
    return env


@main.group("agent")
def agent_cmd():
    """Spawn and manage Hermes agents for autonomous work (T-24)."""


@agent_cmd.command("spawn")
@click.argument("prompt")
@click.option(
    "--skill",
    "skill_name",
    default="",
    help="Trama skill to load (trama-agent:interview, trama-agent:plan, etc.)",
)
@click.option(
    "--profile",
    "profile",
    default="",
    help="Hermes profile to use",
)
@click.option(
    "--background/--foreground",
    default=False,
    help="Run in background (fire-and-forget)",
)
@click.option(
    "--timeout",
    default=300,
    type=int,
    help="Timeout in seconds for foreground runs",
)
def agent_spawn(prompt, skill_name, profile, background, timeout):
    """Spawn a Hermes agent with a prompt and optional skill."""
    import shlex
    import subprocess

    _refuse_approval_skill("spawn", skill_name)

    cmd = ["hermes", "chat", "-q", prompt]

    if skill_name:
        cmd.extend(["--skill", skill_name])
    if profile:
        cmd.extend(["--profile", profile])

    env = _agent_env()

    if background:
        subprocess.Popen(cmd, start_new_session=True, env=env)
        click.echo(
            f"🚀 Agent spawned in background: {' '.join(shlex.quote(c) for c in cmd)}"
        )
    else:
        click.echo(f"▶️  Running agent (timeout: {timeout}s)...")
        result = subprocess.run(
            cmd,
            check=False,
            timeout=timeout,
            capture_output=True,
            text=True,
            env=env,
        )
        if result.stdout:
            click.echo(result.stdout)
        if result.stderr:
            click.echo(result.stderr, err=True)
        if result.returncode != 0:
            click.echo(f"❌ Agent exited with code {result.returncode}", err=True)
            sys.exit(result.returncode)


@agent_cmd.command("multi")
@click.argument("prompt")
@click.option(
    "--agents",
    "-n",
    default=2,
    type=int,
    help="Number of agents to spawn",
)
@click.option(
    "--skill",
    "skill_name",
    default="",
    help="Trama skill to load for all agents",
)
@click.option(
    "--profile",
    "profile",
    default="",
    help="Hermes profile to use",
)
@click.option(
    "--coordinate/--no-coordinate",
    default=True,
    help="Enable inter-agent coordination via shared context",
)
def agent_multi(prompt, agents, skill_name, profile, coordinate):
    """Spawn multiple Hermes agents for parallel work."""
    import subprocess
    import time

    _refuse_approval_skill("multi", skill_name)

    procs = []
    for i in range(agents):
        agent_prompt = f"{prompt}\n\n[Agent {i + 1} of {agents}]"
        if coordinate and i > 0:
            agent_prompt += "\nCoordinate with other agents. Previous agent context will be shared via the session."

        cmd = ["hermes", "chat", "-q", agent_prompt]
        if skill_name:
            cmd.extend(["--skill", skill_name])
        if profile:
            cmd.extend(["--profile", profile])

        proc = subprocess.Popen(cmd, start_new_session=True, env=_agent_env())
        procs.append(proc)
        click.echo(f"🚀 Agent {i + 1}/{agents} started (PID: {proc.pid})")
        time.sleep(0.5)  # Stagger starts

    click.echo(f"✅ All {agents} agents spawned. Monitor with 'ps aux | grep hermes'")
    click.echo("   Use 'trama agent wait' to wait for completion")


@agent_cmd.command("wait")
@click.option(
    "--timeout",
    "-t",
    default=300,
    type=int,
    help="Maximum time to wait in seconds",
)
def agent_wait(timeout):
    """Wait for background agents to complete."""
    import time

    import psutil

    click.echo("⏳ Waiting for background agents...")
    start_time = time.time()
    waited = False

    while time.time() - start_time < timeout:
        hermes_procs = []
        for proc in psutil.process_iter(["pid", "name", "cmdline"]):
            try:
                cmdline = proc.info.get("cmdline") or []
                if any("hermes" in c and "chat" in c for c in cmdline):
                    hermes_procs.append(proc)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        if not hermes_procs:
            if not waited:
                click.echo("✅ No background agents running")
            return

        waited = True
        pids = [str(p.info["pid"]) for p in hermes_procs]
        click.echo(f"  Still running: {', '.join(pids)} ({len(hermes_procs)} agents)")
        time.sleep(3)

    click.echo(
        f"⚠️  Timeout ({timeout}s) reached. Some agents may still be running.", err=True
    )
    sys.exit(1)


@agent_cmd.command("worktree")
@click.argument("prompt")
@click.argument("repo_path", type=click.Path(exists=True))
@click.option(
    "--branch",
    "branch",
    default="",
    help="Branch name (default: auto-generated)",
)
@click.option(
    "--skill",
    "skill_name",
    default="",
    help="Trama skill to load",
)
def agent_worktree(prompt, repo_path, branch, skill_name):
    """Spawn an agent in a git worktree for isolated code changes."""
    import subprocess
    import uuid

    _refuse_approval_skill("worktree", skill_name)

    repo = Path(repo_path).resolve()
    branch = branch or f"agent-{uuid.uuid4().hex[:8]}"

    # Create worktree
    worktree_path = repo.parent / f"{repo.name}-{branch}"
    subprocess.run(
        ["git", "-C", str(repo), "worktree", "add", str(worktree_path), "-b", branch],
        check=True,
    )

    click.echo(f"🌿 Worktree created: {worktree_path} (branch: {branch})")

    # Spawn agent in worktree
    cmd = ["hermes", "chat", "-q", prompt, "-w"]
    if skill_name:
        cmd.extend(["--skill", skill_name])

    click.echo("▶️  Spawning agent in worktree...")
    subprocess.Popen(
        cmd, cwd=str(worktree_path), start_new_session=True, env=_agent_env()
    )
    click.echo(f"🚀 Agent running in {worktree_path}")
    click.echo(f"   Review changes: cd {worktree_path} && git diff")


@agent_cmd.command("skills")
def agent_skills():
    """List available Trama skills for agents."""
    skills = [
        ("trama-agent:interview", "Interview/requirements gathering (T-06)"),
        ("trama-agent:rules", "Business rules extraction (RN-503)"),
        ("trama-agent:architecture", "FastAPI-MVC architecture generation (T-20)"),
        ("trama-agent:plan", "Task plan creation from spec (T-11)"),
        ("trama-agent:board", "Kanban board management (T-13)"),
        ("trama-agent:review", "Code review with security checklist (T-23)"),
        ("trama-agent:implement", "Implement one task, tests first (T-22)"),
        ("trama-agent:agent", "Agent orchestration & workflow"),
    ]

    click.echo("Available Trama skills for agents:")
    for skill, desc in skills:
        click.echo(f"  {skill:<25} {desc}")
    click.echo(
        '\nUsage: trama agent spawn --skill trama-agent:plan "Create a plan from spec"'
    )


if __name__ == "__main__":
    main()
