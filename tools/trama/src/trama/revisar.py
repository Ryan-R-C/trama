"""T-23: trama revisar - motor de revisão de tarefas.

Fornece `review_task` que examina o diff da branch de uma tarefa e
produz um relatório de achados classificado por nível:
  - bloqueia: viola RN, MVC ou segurança
  - corrigir: bug provável
  - sugestão: melhoria opcional
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import click


def get_current_branch(root: Path) -> str | None:
    """Descobre a branch atual do repositório."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip() or None
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def task_id_from_branch(branch: str) -> str | None:
    """Extrai o ID da tarefa de um nome de branch tipo 't-003-2-...'."""
    if not branch:
        return None
    parts = branch.split("-")
    if len(parts) >= 2 and parts[0] == "t" and parts[1].isdigit():
        return f"T-{parts[1].zfill(3)}-{parts[2] if len(parts) > 2 else '1'}"
    return None


def git_diff(root: Path, branch: str) -> str:
    """Retorna o diff entre a branch e o ponto de divergência."""
    try:
        base = subprocess.run(
            ["git", "merge-base", "HEAD", "main"],
            cwd=root,
            capture_output=True,
            text=True,
        ).stdout.strip()
        if not base:
            base = subprocess.run(
                ["git", "merge-base", "HEAD", "master"],
                cwd=root,
                capture_output=True,
                text=True,
            ).stdout.strip()
        if base:
            result = subprocess.run(
                ["git", "diff", base, "HEAD", "--", "app/"],
                cwd=root,
                capture_output=True,
                text=True,
                check=True,
            )
            return result.stdout
        result = subprocess.run(
            ["git", "diff", "--", "app/"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout
    except subprocess.CalledProcessError as exc:
        return f"Erro ao calcular diff: {exc.stderr}"


# --- Regras de segurança e arquitetura (apenas leitura, não altera código) ---

_SQL_TEXT_PATTERNS = [
    "execute(",
    "cursor.execute(",
    "text(",
    "query(",
]


def _has_sql_via_string(text: str) -> bool:
    lower = text.lower()
    return any(p in lower for p in _SQL_TEXT_PATTERNS) and any(
        kw in lower for kw in ["select", "insert", "update", "delete", "drop"]
    )


def _has_secret_log(text: str) -> bool:
    lower = text.lower()
    return any(
        kw in lower for kw in ["secret", "password", "senha", "token", "api_key"]
    )


def review_diff(diff_text: str) -> list[dict]:
    """Analisa o diff e devolve uma lista de achados.

    Cada achado é um dict: {nivel, arquivo, linha, descricao, acao}
    """
    achados: list[dict] = []
    current_file = None

    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            continue
        if line.startswith("@@"):
            continue

        if current_file is None:
            continue

        if line.startswith("+") and not line.startswith("+++"):
            content = line[1:]

            # Segurança: SQL montado com texto do usuário
            if _has_sql_via_string(content):
                achados.append(
                    {
                        "nivel": "bloqueia",
                        "arquivo": current_file,
                        "linha": "-",
                        "descricao": "SQL montado por concatenação ou texto livre (risco de injeção)",
                        "acao": "Usar parâmetros do ORM ou prepared statements",
                    }
                )

            # Segurança: segredo em log
            if _has_secret_log(content) and any(
                kw in content.lower() for kw in ["print", "log", "logger", "debug"]
            ):
                achados.append(
                    {
                        "nivel": "bloqueia",
                        "arquivo": current_file,
                        "linha": "-",
                        "descricao": "Possível vazamento de segredo em log/print",
                        "acao": "Remover dados sensíveis de saída",
                    }
                )

            # Arquitetura: service importando FastAPI
            if "fastapi" in content.lower() and any(
                p in current_file for p in ["/services/", "/repositories/", "/models/"]
            ):
                achados.append(
                    {
                        "nivel": "corrigir",
                        "arquivo": current_file,
                        "linha": "-",
                        "descricao": "Service/repo/model importa FastAPI (camada MVC violada)",
                        "acao": "Mover lógica FastAPI para o controller",
                    }
                )

    return achados


def review_task(task_id: str, root: Path = Path(".")) -> Path:
    """Revisa a branch de uma tarefa e escreve docs/reviews/<ID>.md."""
    root = Path(root).resolve()
    branch = get_current_branch(root)

    if not branch:
        click.echo("❌ Não foi possível descobrir a branch atual", err=True)
        raise SystemExit(1)

    inferred = task_id_from_branch(branch)
    if inferred and inferred != task_id:
        click.echo(
            f"⚠️  Branch '{branch}' parece ser a tarefa {inferred}, não {task_id}",
            err=True,
        )

    diff_text = git_diff(root, branch)
    achados = review_diff(diff_text)

    # Classifica
    bloqueia = [a for a in achados if a["nivel"] == "bloqueia"]
    corrigir = [a for a in achados if a["nivel"] == "corrigir"]
    sugestao = [a for a in achados if a["nivel"] == "sugestao"]

    if bloqueia:
        veredito = "bloqueado"
    elif corrigir:
        veredito = "aprovado com ressalvas"
    else:
        veredito = "aprovado"

    # Escreve o relatório
    reviews_dir = root / "docs" / "reviews"
    reviews_dir.mkdir(parents=True, exist_ok=True)
    report_path = reviews_dir / f"{task_id}.md"

    lines: list[str] = []
    lines.append(f"# Revisão de {task_id}")
    lines.append("")
    lines.append(f"Branch: {branch}")
    lines.append(f"Veredito: {veredito}")
    lines.append("")

    if achados:
        lines.append("## Achados")
        lines.append("")
        for a in achados:
            lines.append(f"- **{a['nivel']}** — {a['arquivo']}:{a['linha']}")
            lines.append(f"  - {a['descricao']}")
            lines.append(f"  - Ação: {a['acao']}")
    else:
        lines.append("## Achados")
        lines.append("")
        lines.append("Nenhum achado crítico encontrado.")

    lines.append("")
    lines.append("---")
    lines.append("Checklist de segurança aplicado:")
    lines.append("- [ ] Entrada validada nas views (schemas Pydantic)")
    lines.append("- [ ] Autorização checada no service")
    lines.append("- [ ] SQL apenas com parâmetros (sem concatenação)")
    lines.append("- [ ] Sem segredo em log, erro ou resposta")
    lines.append("- [ ] Erros sem stack trace para o cliente")
    lines.append("- [ ] Dependência nova justificada")

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    click.echo(f"✅ revisão gravada: {report_path}")
    return report_path
