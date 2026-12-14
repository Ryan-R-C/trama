"""T-12: aprovações humanas (RN-503).

Cada aprovação é um arquivo JSON em ``.trama/approvals/`` guardando o
hash SHA-256 do documento normalizado (LF, sem espaços no fim das
linhas). Mudou o documento, a aprovação deixa de valer. O histórico
fica no git; o CI roda ``verify-approvals`` e recusa o PR se uma
aprovação foi criada por commit do bot ou do agente.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import re
import subprocess
from pathlib import Path

from trama.contracts.approval import Approval

APPROVALS_DIR = Path(".trama") / "approvals"


def _approve_home_directory(root: Path) -> Path:
    """Raiz onde ficam as aprovações (``<root>/.trama/approvals``)."""
    return root / APPROVALS_DIR


def _git_config_approver(root: Path) -> str:
    """Aprovador padrão: ``$TRAMA_APPROVED_BY`` > ``git config user.*``."""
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


# Padrões de autor de commit de bot/CI: aprovação gravada por eles não vale.
BOT_AUTHOR_PATTERNS = [
    r"trama[-_ ]?ci",
    r"github\[(actions|runner)\]",
    r"trama-ci@users\.noreply",
    r"actions-user",
    r"\[bot\]",
    r"noreply\.github\.com$",
]


def compute_document_hash(doc_path: Path) -> str:
    """SHA-256 do documento normalizado (LF, sem espaços no fim das linhas).

    Bytes são lidos e os fins de linha normalizados explicitamente
    (CRLF/CR → LF), para que CRLF e LF produzam o mesmo hash.
    """
    raw = doc_path.read_bytes().decode("utf-8")
    raw = raw.replace("\r\n", "\n").replace("\r", "\n")
    normalized = "\n".join(line.rstrip() for line in raw.splitlines())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _slug_doc(documento: str) -> str:
    stem = Path(documento).stem
    return re.sub(r"[^A-Za-z0-9_-]+", "-", stem).strip("-") or "doc"


def approval_path(root: Path, tipo: str, documento: str, em: str) -> Path:
    """Caminho .trama/approvals/<tipo>-<slug-doc>-<data>.json."""
    dia = em[:10]
    return root / APPROVALS_DIR / f"{tipo}-{_slug_doc(documento)}-{dia}.json"


def record_approval(
    root: Path,
    tipo: str,
    documento: str,
    aprovado_por: str,
    origem: str,
    observacoes: str = "",
    em: str = "",
) -> Path:
    """Grava uma nova aprovação calculando o hash do documento atual.

    Para plano (T-14), grava tarefa e escopo das tarefas no arquivo.
    """
    from trama.contracts.approval import EscopoTarefa

    doc_path = root / documento
    agora = em or _dt.datetime.now(_dt.UTC).astimezone().isoformat(timespec="seconds")
    tarefa = ""
    escopo_tarefas: list[EscopoTarefa] = []
    if tipo == "plano" and doc_path.exists():
        from trama.cli_helpers import load_plan_document

        plano = load_plan_document(doc_path)
        for task in plano.get("tarefas", []) or []:
            if isinstance(task, dict):
                escopo_tarefas.append(
                    EscopoTarefa(
                        id=str(task.get("id", "")),
                        arquivos=list(task.get("arquivos", []) or []),
                    )
                )
        if escopo_tarefas:
            tarefa = escopo_tarefas[0].id
    approval = Approval(
        versao=1,
        tipo=tipo,
        documento=documento,
        sha256=compute_document_hash(doc_path),
        aprovado_por=aprovado_por,
        em=agora,
        origem=origem,
        observacoes=observacoes,
        tarefa=tarefa,
        escopo_tarefas=escopo_tarefas,
    )
    path = approval_path(root, tipo, documento, approval.em)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(approval.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return path


def _is_bot_author(name: str, email: str) -> bool:
    """True se o autor do commit é bot/CI (padrões conhecidos).

    Função pura: a classificação não admite aprovação criada por bot.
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


def latest_valid_approval(root: Path, tipo: str, doc_path: Path) -> dict | None:
    """A mais recente aprovação de ``tipo`` cujo hash bate com o documento.

    Cada aprovação é um arquivo novo; vale a mais recente cujo hash
    bate com o documento atual. Sem aprovação válida, devolve None.
    """
    approvals_dir = root / APPROVALS_DIR
    if not approvals_dir.exists():
        return None
    documento_rel = doc_path.relative_to(root).as_posix()
    candidates: list[tuple[str, dict, Path]] = []
    for file in approvals_dir.glob(f"{tipo}-*.json"):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if data.get("tipo") != tipo or data.get("documento") != documento_rel:
            continue
        candidates.append((data.get("em", ""), data, file))
    candidates.sort(key=lambda item: item[0], reverse=True)
    for _em, data, _file in candidates:
        if data.get("sha256") == compute_document_hash(doc_path):
            return data
    return None


def verify_approvals(root: Path) -> list[str]:
    """Conferência de CI: hash bate e autor do commit não é bot.

    Devolve a lista de problemas (vazia = verde).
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
            problems.append(f"{file.name}: arquivo inválido ({e})")
            continue
        doc_path = root / approval.documento
        if not doc_path.exists():
            problems.append(f"{file.name}: documento ausente: {approval.documento}")
            continue
        if compute_document_hash(doc_path) != approval.sha256:
            problems.append(
                f"{file.name}: hash não bate com {approval.documento} "
                "(documento mudou depois da aprovação)"
            )
        author = _last_commit_author(root, file.relative_to(root))
        if author and _is_bot_author(*author):
            name, email = author
            problems.append(
                f"{file.name}: criada por commit de bot ({name} <{email}>); "
                "aprovação precisa ser gravada por humano"
            )
    return problems
