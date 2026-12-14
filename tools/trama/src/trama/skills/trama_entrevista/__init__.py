"""Skill trama-entrevista: Extrai especificação estruturada (Spec) a partir de um briefing em Markdown."""

import re
from pathlib import Path

from trama.contracts.spec import RegraNegocio, Spec


def extract_spec_from_briefing(
    briefing_path: Path, project_name: str = "MinhaAplicacao"
) -> Spec:
    """Lê um arquivo de briefing Markdown e extrai ID, briefing, objetivos e regras de negócio."""
    content = briefing_path.read_text(encoding="utf-8")

    # Extrair título ou usar default
    title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
    title_match.group(1).strip() if title_match else project_name

    # Extrair objetivos (seções com 'Objetivo' ou 'Goals')
    objetivos = []
    for match in re.finditer(
        r"##\s+Objetivos?\n(.*?)(?=\n##|\Z)", content, re.DOTALL | re.IGNORECASE
    ):
        lines = match.group(1).strip().split("\n")
        for line in lines:
            cleaned = re.sub(r"^[-*]\s*", "", line).strip()
            if cleaned:
                objetivos.append(cleaned)

    if not objetivos:
        objetivos = ["Desenvolver a aplicação conforme briefing."]

    # Extrair regras de negócio (padrão RN-001 ou similar)
    regras = []
    rn_matches = re.finditer(r"(RN-\d{1,3}):\s*(.*)", content)
    for m in rn_matches:
        rn_id = m.group(1)
        descricao = m.group(2).strip()
        regras.append(
            RegraNegocio(
                id=rn_id,
                regra=descricao,
                exemplo=f"Exemplo de {rn_id}",
                teste_esperado=f"test_{rn_id.lower()}",
                origem="briefing",
            )
        )

    if not regras:
        regras.append(
            RegraNegocio(
                id="RN-01",
                regra="A aplicação deve funcionar corretamente.",
                exemplo="Usuário acessa a página inicial",
                teste_esperado="test_rn01_basico",
                origem="gerado",
            )
        )

    return Spec(
        versao=1,
        briefing=content[:500],  # Primeiros 500 chars como resumo do briefing
        objetivos=objetivos,
        regras=regras,
    )
