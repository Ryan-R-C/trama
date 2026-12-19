"""CLI for Trama tools."""

import json
import re
import sys
from pathlib import Path

import click
import yaml
from pydantic import ValidationError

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
def main():
    """Trama CLI tools."""


@main.command()
@click.argument("doc_type", type=click.Choice(list(CONTRACTS.keys())))
@click.argument("file_path", type=click.Path(exists=True))
def validate(doc_type, file_path):
    """Validate a Spec, Approval, Board or Plan document."""
    path = Path(file_path)
    try:
        text = path.read_text(encoding="utf-8")
        if path.suffix in [".yaml", ".yml"]:
            data = yaml.safe_load(text)
        elif text.lstrip().startswith("---"):
            # Plan in Markdown: contract lives in YAML frontmatter (T-06).
            fm = text.split("---", 2)[1]
            data = yaml.safe_load(fm)
        else:
            data = json.loads(text)

        CONTRACTS[doc_type](**data)
        click.echo(f"✅ {file_path} is valid {doc_type}.")
    except ValidationError as e:
        click.echo(f"❌ {file_path} invalid {doc_type}: {e}", err=True)
        sys.exit(1)
    except Exception as e:  # noqa: BLE001
        click.echo(
            f"❌ An unexpected error occurred while validating {file_path}: {e}",
            err=True,
        )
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
    type=click.Path(exists=True),
    help="Approved spec (JSON) to generate plan from",
)
@click.option("--title", "title", default="", help="Plan title")
@click.option(
    "--plans-dir", default="docs/plans", type=click.Path(), help="Plans directory"
)
def plan_new(spec_path, title, plans_dir):
    """Generate a valid plan from an approved spec (T-11)."""
    from trama.plans import create_plan, write_plan_file

    spec = Spec.model_validate_json(Path(spec_path).read_text(encoding="utf-8"))
    plans = Path(plans_dir)
    plan = create_plan(spec, plans_dir=plans, title=title)
    path = write_plan_file(plan, plans_dir=plans)
    click.echo(f"✅ plan created: {path}")
    click.echo(f"   {len(plan.tasks)} tasks, RN: {', '.join(plan.rn)}")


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

    from trama.approvals import APPROVALS_DIR, compute_document_hash

    root = Path(root_path)
    approvals_dir = root / APPROVALS_DIR
    if not approvals_dir.exists():
        click.echo("no approvals registered")
        return
    candidates: list[tuple[str, dict]] = []
    for file in approvals_dir.glob(f"{type}-*.json"):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        # Support both old Portuguese and new English field names
        if data.get("type") == type or data.get("tipo") == type:
            candidates.append((data.get("at", ""), data))
    if not candidates:
        click.echo("no approvals registered")
        return
    candidates.sort(key=lambda item: item[0], reverse=True)
    _at, data = candidates[0]
    doc_path = root / (data.get("document") or data.get("documento", ""))
    if doc_path.exists() and compute_document_hash(doc_path) == (data.get("sha256")):
        click.echo(
            f"valid — {data.get('document', data.get('documento', ''))} "
            f"approved by {data.get('approved_by', data.get('aprovado_por', ''))}"
        )
    else:
        change_msg = (
            "changed after approval" if not doc_path.exists() else "hash mismatch"
        )
        click.echo(
            f"invalid — {data.get('document', data.get('documento', ''))} {change_msg}"
        )


@main.command("approve")
@click.argument("type", type=click.Choice(["spec", "plan", "pr"]))
@click.argument("document", type=click.Path(exists=True))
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
        rel = doc_path.relative_to(root).as_posix()
    except ValueError:
        rel = doc_path.as_posix()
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
    type=click.Path(),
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
    "--path", "board_path", default=".trama/board.json", type=click.Path(exists=True)
)
def board_show(board_path):
    """Show the board by column."""
    from trama.board import load_board

    board = load_board(Path(board_path))
    for col in board.columns:
        cards = [c for c in board.cards if c.column == col]
        click.echo(f"\n{col} ({len(cards)})")
        for card in cards:
            click.echo(f"  [{card.id}] {card.title}")


@board_cmd.command("move")
@click.argument("card_id")
@click.argument("to")
@click.option(
    "--path", "board_path", default=".trama/board.json", type=click.Path(exists=True)
)
def board_move(card_id, to, board_path):
    """Move a card one step forward (checks the table)."""
    from trama.board import BoardError, move_card

    try:
        card = move_card(Path(board_path), card_id, to)
    except BoardError as e:
        click.echo(f"❌ {e}", err=True)
        sys.exit(1)
    click.echo(f"✅ {card.id} → {card.column}")


@board_cmd.command("add")
@click.option("--title", "title", required=True, help="Card title")
@click.option(
    "--plan",
    "plan",
    required=True,
    type=click.Path(exists=True),
    help="Plan path",
)
@click.option(
    "--path", "board_path", default=".trama/board.json", type=click.Path(exists=True)
)
def board_add(title, plan, board_path):
    """Create a card (one per task when building the plan)."""
    from trama.board import create_card

    card = create_card(Path(board_path), title=title, plan=plan)
    click.echo(f"✅ card created: {card.id} (Ideas) — {card.title}")


@main.command()
@click.option("--briefing", required=True, help="Path to briefing markdown file")
@click.option("--name", default="MyApplication", help="Project name")
@click.option("--dest", default="src/my_app", help="Output directory")
def init_cmd(briefing, name, dest):
    """Create a product scaffold from a briefing.

    Flow:
    1. Copy the briefing, unchanged, to docs/spec/00-briefing.md
    2. Generate the fastapi-mvc skeleton
    3. Create the Kanban board

    The spec comes from the trama-entrevista and trama-regras skills, and
    the plan from trama-plano; nothing here invents objectives or rules.
    """
    from trama.init_project import init_project

    result = init_project(Path(dest), Path(briefing).resolve(), name)
    click.echo(f"✅ project created in: {dest}")
    click.echo(f"   briefing: {result.briefing_path}")
    click.echo(f"   board: {result.board_path}")
    click.echo(f"   {len(result.files)} files created")
    click.echo("\nNext steps:")
    click.echo(f"  $ cd {dest}")
    click.echo("  /trama-entrevista, then /trama-regras and /trama-plano")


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
    type=click.Path(exists=True),
    help="Path to plan file",
)
@click.option("--board", "board_path", default=".trama/board.json", type=click.Path())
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
    type=click.Path(exists=True),
    help="Path to plan file",
)
@click.option("--board", "board_path", default=".trama/board.json", type=click.Path())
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


# --- T-22: implement ------------------------------------------------------


@main.group("implement")
def implement_cmd():
    """Implementation status of the plan's tasks (T-22).

    The code itself is written by the trama-implementar skill, tests first.
    """


@implement_cmd.command("status")
@click.option(
    "--plan",
    "plan_path",
    required=True,
    type=click.Path(exists=True),
    help="Path to plan file",
)
@click.option("--project-root", "root", default=".", type=click.Path())
def implement_status(plan_path, root):
    """Show implementation status of all tasks in a plan."""
    from trama.implementar import show_task_status

    plan = _load_plan(plan_path)

    click.echo(f"Implementation status for plan: {plan.title}")
    click.echo("=" * 50)

    for task in plan.tasks:
        result = show_task_status(
            task.id,
            plan,
            None,  # Board not needed for file status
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
    """Exit 0 only if docs/reviews/<ID>.md approves the task with no open block."""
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
        click.echo(f"   Run the trama-revisar skill for {task_id}", err=True)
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
    help="Trama skill to load (trama-entrevista, trama-plano, etc.)",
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
        ("trama-entrevista", "Interview/requirements gathering (T-06)"),
        ("trama-regras", "Business rules extraction (RN-503)"),
        ("trama-arquitetura", "FastAPI-MVC architecture generation (T-20)"),
        ("trama-plano", "Task plan creation from spec (T-11)"),
        ("trama-quadro", "Kanban board management (T-13)"),
        ("trama-revisar", "Code review with security checklist (T-23)"),
        ("trama-implementar", "Implement one task, tests first (T-22)"),
        ("trama-agente", "Agent orchestration & workflow"),
    ]

    click.echo("Available Trama skills for agents:")
    for skill, desc in skills:
        click.echo(f"  {skill:<25} {desc}")
    click.echo(
        '\nUsage: trama agent spawn --skill trama-plano "Create a plan from spec"'
    )


# --- T-25: projects --------------------------------------------------------


@main.group("project")
def project_cmd():
    """Manage project grouping of chats (T-25)."""


@project_cmd.command("list")
def project_list():
    """List all projects and their chats."""
    from trama.projects import list_projects

    projects = list_projects()
    for name, proj in projects.items():
        click.echo(f"\n{name} ({len(proj.chats)} chats, {len(proj.files)} files)")
        if proj.description:
            click.echo(f"  {proj.description}")


@project_cmd.command("create")
@click.argument("name")
@click.option("--desc", "description", default="", help="Project description")
def project_create(name, description):
    """Create a new project."""
    from trama.projects import create_project

    try:
        create_project(name, description)
        click.echo(f"✅ Project '{name}' created")
    except ValueError as e:
        click.echo(f"❌ {e}", err=True)
        sys.exit(1)


@project_cmd.command("assign")
@click.argument("chat_id")
@click.argument("project")
def project_assign(chat_id, project):
    """Assign a chat to a project."""
    from trama.projects import assign_chat_to_project

    try:
        assign_chat_to_project(chat_id, project)
        click.echo(f"✅ Chat {chat_id} assigned to {project}")
    except ValueError as e:
        click.echo(f"❌ {e}", err=True)
        sys.exit(1)


@project_cmd.command("files")
@click.argument("project")
def project_files(project):
    """List files in a project."""
    from trama.projects import get_project_files

    files = get_project_files(project)
    if not files:
        click.echo(f"No files in project '{project}'")
        return

    click.echo(f"Files in {project}:")
    for f in files:
        click.echo(f"  {f}")


@project_cmd.command("generalize")
def project_generalize():
    """Move all chats without subject to General project."""
    from trama.projects import ensure_general_project, load_projects, save_projects

    projects = load_projects()
    ensure_general_project(projects)
    save_projects(projects)
    click.echo("✅ Projects synchronized with General project")


@project_cmd.command("add-files")
@click.argument("project")
@click.argument("files", nargs=-1)
def project_add_files(project, files):
    """Add files to a project (associates files with chats in that project)."""
    from trama.projects import add_files_to_project

    try:
        add_files_to_project(project, list(files))
        click.echo(f"✅ Files added to {project}:")
        for f in files:
            click.echo(f"   - {f}")
    except ValueError as e:
        click.echo(f"❌ {e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
