<!-- Template T-07. Copie para .github/PULL_REQUEST_TEMPLATE.md. -->

## O que muda

<Uma ou duas frases: objetivo, plano (docs/plans/NNN-*.md) e RN cobertas.>

## Arquivos

- `<caminho>` — <o que mudou>

## Checks

- [ ] `make check` verde (ruff, format, mypy, pytest, import-linter)
- [ ] Testes das RN citadas no plano passam
- [ ] Sem segredos expostos

## Aprovações

- [ ] Spec aprovada (`.trama/approvals/spec-…json`) com hash batendo com o documento atual
- [ ] Plano aprovado (`.trama/approvals/plano-…json`) com hash batendo com o documento atual
