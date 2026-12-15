"""T-11: criação de planos (docs/plans/NNN-slug.md).

Um plano nasce do spec aprovado: o hash do spec vai para o frontmatter,
cada RN vira uma tarefa de uma única camada com até 5 arquivos (glob
aceito) e um nome de teste por RN. O corpo explica o contexto em até
uma página; a lista ``arquivos`` é o que o hook de escopo libera.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from trama.contracts.plan import Plan, Task
from trama.contracts.spec import Spec

MAX_ARQUIVOS_POR_TAREFA = 5
CAMADAS = ["model", "repository", "service", "controller", "view"]

# Molde de arquivos por camada (convenção fastapi-mvc do roadmap).
ARQUIVOS_POR_CAMADA = {
    "model": ["app/models/{slug}.py", "tests/models/test_{slug}.py"],
    "repository": ["app/repositories/{slug}_repository.py"],
    "service": [
        "app/services/{slug}_service.py",
        "tests/services/test_{slug}_service.py",
    ],
    "controller": ["app/api/v1/{slug}.py", "tests/api/test_{slug}_api.py"],
    "view": ["app/templates/{slug}.html"],
}


def next_plan_number(plans_dir: Path) -> int:
    """Próximo número NNN com base nos planos existentes (001-vira-002)."""
    if not plans_dir.exists():
        return 1
    highest = 0
    for path in plans_dir.glob("*.md"):
        match = re.match(r"^(\d{1,3})-", path.name)
        if match:
            highest = max(highest, int(match.group(1)))
    return highest + 1


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "plano"


def _sha256_documento(texto: str) -> str:
    """Hash SHA-256 do documento normalizado (LF, sem espaços no fim da linha)."""
    normalized = "\n".join(line.rstrip() for line in texto.splitlines())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _slug_da_regra(rn_id: str, regra: str) -> str:
    palavras = re.sub(r"[^a-z0-9\s]", "", regra.lower()).split()[:4]
    return _slugify("_".join(palavras)) or rn_id.lower()


def create_plan(spec: Spec, plans_dir: Path, titulo: str = "") -> Plan:
    """Gera um Plan válido a partir de um Spec aprovado.

    Uma tarefa por regra de negócio, na primeira camada cujo molde cabe
    no limite de arquivos; o hash do spec vem do JSON canônico (o mesmo
    que ``trama validate`` usaria).
    """
    numero = next_plan_number(plans_dir)
    spec_hash = _sha256_documento(spec.model_dump_json())

    tarefas: list[Task] = []
    for i, rn in enumerate(spec.regras, 1):
        camada = CAMADAS[min(i - 1, len(CAMADAS) - 1)]
        slug = _slug_da_regra(rn.id, rn.regra)
        arquivos = [a.format(slug=slug) for a in ARQUIVOS_POR_CAMADA[camada]]
        tarefas.append(
            Task(
                id=f"T-{numero:03d}-{i}",
                titulo=rn.regra,
                camada=camada,
                arquivos=arquivos[:MAX_ARQUIVOS_POR_TAREFA],
                aceite=[rn.exemplo],
                testes=[rn.teste_esperado],
            )
        )

    return Plan(
        id=f"{numero:03d}",
        titulo=titulo or spec.objetivos[0],
        spec_sha256=spec_hash,
        rn=[rn.id for rn in spec.regras],
        tarefas=tarefas,
        riscos=[],
    )


def render_plan_markdown(plan: Plan, contexto: str = "") -> str:
    """Serializa o plano em Markdown com frontmatter YAML (formato T-06)."""
    from io import StringIO

    import yaml

    data = plan.model_dump(exclude_none=True)
    buf = StringIO()
    yaml.safe_dump(data, buf, sort_keys=False, allow_unicode=True, width=88)
    corpo = contexto.strip() or (
        f"# Plano {plan.id} — {plan.titulo}\n\n"
        "Cada tarefa toca uma única camada e declara os arquivos permitidos — "
        "glob aceito. É essa lista que o hook de escopo libera para edição."
    )
    return f"---\n{buf.getvalue()}---\n\n{corpo}\n"


def write_plan_file(plan: Plan, plans_dir: Path, contexto: str = "") -> Path:
    """Grava docs/plans/NNN-slug.md e devolve o caminho."""
    plans_dir.mkdir(parents=True, exist_ok=True)
    path = plans_dir / f"{plan.id}-{_slugify(plan.titulo)}.md"
    path.write_text(render_plan_markdown(plan, contexto), encoding="utf-8")
    return path
