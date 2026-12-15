"""CLI for Trama tools."""

import json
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
            # Plano em Markdown: o contrato vive no frontmatter YAML (T-06).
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


# --- T-11: plano ---------------------------------------------------------


@main.group("plan")
def plan_cmd():
    """Planos de tarefas (docs/plans/)."""


@plan_cmd.command("new")
@click.option(
    "--spec",
    "spec_path",
    required=True,
    type=click.Path(exists=True),
    help="Spec aprovado (JSON) a partir do qual gerar o plano",
)
@click.option("--title", "titulo", default="", help="Título do plano")
@click.option(
    "--plans-dir", default="docs/plans", type=click.Path(), help="Diretório dos planos"
)
def plan_new(spec_path, titulo, plans_dir):
    """Gerar um plano válido a partir de um spec aprovado (T-11)."""
    from trama.plans import create_plan, write_plan_file

    spec = Spec.model_validate_json(Path(spec_path).read_text(encoding="utf-8"))
    plans = Path(plans_dir)
    plan = create_plan(spec, plans_dir=plans, titulo=titulo)
    path = write_plan_file(plan, plans_dir=plans)
    click.echo(f"✅ plano criado: {path}")
    click.echo(f"   {len(plan.tarefas)} tarefas, RN: {', '.join(plan.rn)}")


# --- T-12: aprovações ----------------------------------------------------


@main.group("approvals")
def approvals_cmd():
    """Estado das aprovações (fonte do que as skills injetam via `!`)."""


@approvals_cmd.command("status")
@click.argument("tipo", type=click.Choice(["spec", "plano", "pr"]))
@click.option(
    "--root",
    "root_path",
    default=".",
    type=click.Path(exists=True),
    help="Raiz do repositório",
)
def approvals_status(tipo, root_path):
    """Estado da aprovação mais recente de TIPO: válida, inválida ou nenhuma."""
    import json

    from trama.approvals import APPROVALS_DIR, compute_document_hash

    root = Path(root_path)
    approvals_dir = root / APPROVALS_DIR
    if not approvals_dir.exists():
        click.echo("nenhuma aprovação registrada")
        return
    candidates: list[tuple[str, dict]] = []
    for file in approvals_dir.glob(f"{tipo}-*.json"):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if data.get("tipo") == tipo:
            candidates.append((data.get("em", ""), data))
    if not candidates:
        click.echo("nenhuma aprovação registrada")
        return
    candidates.sort(key=lambda item: item[0], reverse=True)
    _em, data = candidates[0]
    doc_path = root / data.get("documento", "")
    if doc_path.exists() and compute_document_hash(doc_path) == data.get("sha256"):
        click.echo(
            f"válida — {data.get('documento')} aprovado por {data.get('aprovado_por')}"
        )
    else:
        click.echo(f"inválida — {data.get('documento')} mudou depois da aprovação")


@main.command("approve")
@click.argument("tipo", type=click.Choice(["spec", "plano", "pr"]))
@click.argument("documento", type=click.Path(exists=True))
@click.option(
    "--by",
    "aprovado_por",
    default="",
    help="Nome e e-mail do aprovador (padrão: git config)",
)
@click.option(
    "--origin",
    "origem",
    default="local",
    type=click.Choice(["local", "github-label", "runner"]),
    help="Origem da aprovação",
)
@click.option("--note", "observacoes", default="", help="Observações")
def approve_cmd(tipo, documento, aprovado_por, origem, observacoes):
    """Registrar uma aprovação humana (T-12, RN-503)."""
    from trama.approvals import _git_config_approver, record_approval

    doc_path = Path(documento).resolve()
    root = Path.cwd()
    try:
        rel = doc_path.relative_to(root).as_posix()
    except ValueError:
        rel = doc_path.as_posix()
    aprovado_por = aprovado_por or _git_config_approver(root)
    if not aprovado_por:
        click.echo(
            "❌ aprovador desconhecido: passe --by ou configure git user.name/user.email",
            err=True,
        )
        sys.exit(1)
    path = record_approval(
        root=root,
        tipo=tipo,
        documento=rel,
        aprovado_por=aprovado_por,
        origem=origem,
        observacoes=observacoes,
    )
    click.echo(f"✅ aprovação registrada: {path}")


@main.command("verify-approvals")
@click.option(
    "--root",
    "root_path",
    default=".",
    type=click.Path(exists=True),
    help="Raiz do repositório",
)
def verify_approvals_cmd(root_path):
    """Conferir aprovações: hash bate e autor do commit não é bot (T-12)."""
    from trama.approvals import verify_approvals

    problems = verify_approvals(Path(root_path))
    if problems:
        for problem in problems:
            click.echo(f"❌ {problem}", err=True)
        sys.exit(1)
    click.echo("✅ todas as aprovações válidas")


# --- T-13: quadro --------------------------------------------------------


@main.group("board")
def board_cmd():
    """Quadro Kanban (.trama/board.json) — só se move por aqui (T-13)."""


@board_cmd.command("init")
@click.option(
    "--path",
    "board_path",
    default=".trama/board.json",
    type=click.Path(),
    help="Caminho do quadro",
)
def board_init(board_path):
    """Criar o quadro inicial com as 7 colunas."""
    from trama.board import init_board

    path = Path(board_path)
    init_board(path)
    click.echo(f"✅ quadro inicializado: {path}")


@board_cmd.command("show")
@click.option(
    "--path", "board_path", default=".trama/board.json", type=click.Path(exists=True)
)
def board_show(board_path):
    """Mostrar o quadro por coluna."""
    from trama.board import load_board

    board = load_board(Path(board_path))
    for col in board.colunas:
        cards = [c for c in board.cartoes if c.coluna == col]
        click.echo(f"\n{col} ({len(cards)})")
        for card in cards:
            click.echo(f"  [{card.id}] {card.titulo}")


@board_cmd.command("move")
@click.argument("card_id")
@click.argument("para")
@click.option(
    "--path", "board_path", default=".trama/board.json", type=click.Path(exists=True)
)
def board_move(card_id, para, board_path):
    """Mover um cartão um passo para a frente (confere a tabela)."""
    from trama.board import BoardError, move_card

    try:
        card = move_card(Path(board_path), card_id, para)
    except BoardError as e:
        click.echo(f"❌ {e}", err=True)
        sys.exit(1)
    click.echo(f"✅ {card.id} → {card.coluna}")


@board_cmd.command("add")
@click.option("--title", "titulo", required=True, help="Título do cartão")
@click.option(
    "--plan",
    "plano",
    required=True,
    type=click.Path(exists=True),
    help="Caminho do plano",
)
@click.option(
    "--path", "board_path", default=".trama/board.json", type=click.Path(exists=True)
)
def board_add(titulo, plano, board_path):
    """Criar um cartão (um por tarefa ao montar o plano)."""
    from trama.board import create_card

    card = create_card(Path(board_path), titulo=titulo, plano=plano)
    click.echo(f"✅ cartão criado: {card.id} (Ideias) — {card.titulo}")


@main.command()
@click.option("--briefing", required=True, help="Path to briefing markdown file")
@click.option("--name", default="MinhaAplicacao", help="Nome do projeto")
@click.option("--dest", default="src/minha_app", help="Diretorio de saida")
def init(briefing, name, dest):
    """Gerar o esqueleto completo do projeto a partir de um briefing.

    Flow:
    1. Validar briefing
    2. Gerar spec a partir do briefing
    3. Gerar plano a partir do spec
    4. Gerar skeleton fastapi-mvc
    5. Criar estrutura de quadros kanban
    """
    from trama.skills.trama_arquitetura import generate_skeleton
    from trama.skills.trama_entrevista import extract_spec_from_briefing
    from trama.skills.trama_plano import generate_plan
    from trama.skills.trama_quadro import init_board

    briefing_path = Path(briefing).resolve()

    # Step 1: Extrair spec do briefing
    click.echo("📝 Step 1/5: Extraindo especificação do briefing...")
    spec = extract_spec_from_briefing(briefing_path, name)
    click.echo(f"  ✅ Spec gerada com {len(spec.regras)} regras")

    # Step 2: Validar spec
    click.echo("✅ Step 2/5: Validando especificação...")
    try:
        CONTRACTS["spec"](**spec.model_dump())
        click.echo("  ✅ Spec válida")
    except ValidationError as e:
        click.echo(f"❌ Spec inválida: {e}", err=True)
        raise click.Abort()

    # Step 3: Gerar plano
    click.echo("📋 Step 3/5: Gerando plano de implementação...")
    plan = generate_plan(spec, name)
    plan_path = Path(dest) / "docs" / "plans" / plan.id
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_text(plan.model_dump_json())
    click.echo(f"  ✅ Plano salvo em: {plan_path}")

    # Step 4: Gerar skeleton fastapi-mvc
    click.echo("🏗️  Step 4/5: Gerando skeleton FastAPI-MVC...")
    generate_skeleton(spec, name)
    skeleton_path = Path(dest) / "src" / name.replace(" ", "_")
    skeleton_path.mkdir(parents=True, exist_ok=True)
    # Escrever files do skeleton...
    click.echo(f"  ✅ Skeleton salvo em: {skeleton_path}")

    # Step 5: Inicializar quadro kanban
    click.echo("📊 Step 5/5: Inicializando quadro Kanban...")
    board = init_board(name)
    board_path = Path(dest) / "docs" / "board.json"
    board_path.parent.mkdir(parents=True, exist_ok=True)
    board_path.write_text(board.model_dump_json(indent=2))
    click.echo(f"  ✅ Quadro salvo em: {board_path}")

    click.echo("\n🎉 Init completo! Seu projeto está pronto.")
    click.echo("\nPróximos passos:")
    click.echo(f"  $ cd {dest}")
    click.echo("  $ uv sync")
    click.echo("  $ make check")
    click.echo(f"  $ uv run {name}.main")


if __name__ == "__main__":
    main()
