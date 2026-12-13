"""CLI for Trama tools."""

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
        click.echo(f"\u2705 {file_path} is valid {doc_type}.")
    except (ValidationError, Exception) as e:
        click.echo(f"\u274c {file_path} invalid {doc_type}: {e}", err=True)
        exit(1)

if __name__ == "__main__":
    main()
