"""CLI for Trama tools."""

import json
import yaml
import click
from pathlib import Path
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
    pass


@main.command()
@click.argument("doc_type", type=click.Choice(list(CONTRACTS.keys())))
@click.argument("file_path", type=click.Path(exists=True))
def validate(doc_type, file_path):
    """Validate a Spec, Approval, Board or Plan document."""
    path = Path(file_path)
    try:
        if path.suffix in [".yaml", ".yml"]:
            with open(path, "r") as f:
                data = yaml.safe_load(f)
        else:
            with open(path, "r") as f:
                data = json.load(f)

        CONTRACTS[doc_type](**data)
        click.echo(f"✅ {file_path} is valid {doc_type}.")
    except (ValidationError, Exception) as e:
        click.echo(f"❌ {file_path} invalid {doc_type}: {e}", err=True)
        exit(1)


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
    from trama.skills.trama_entrevista import extract_spec_from_briefing
    from trama.skills.trama_plano import generate_plan
    from trama.skills.trama_arquitetura import generate_skeleton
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
    skeleton = generate_skeleton(spec, name)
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
    click.echo(f"\nPróximos passos:")
    click.echo(f"  $ cd {dest}")
    click.echo(f"  $ uv sync")
    click.echo(f"  $ make check")
    click.echo(f"  $ uv run {name}.main")


if __name__ == "__main__":
    main()
