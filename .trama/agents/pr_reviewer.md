# Subagent: Trama PR Reviewer

## Trigger
> Use quando precisar revisar um Pull Request automaticamente, verificando contratos, regras de negócio, testes e padrões do projeto.

## Comportamento
O subagent `trama-pr-reviewer` recebe um PR (via URL, número ou diff) e produz:
1. **Validação de contratos** — verifica se arquivos alterados passam `trama validate`
2. **Cobertura de RN** — verifica se as regras de negócio relacionadas estão testadas
3. **Testes** — roda `make check` e reporta falhas
4. **Padrões de código** — verifica linting, formatação, imports
5. **Segurança** — verifica segredos (gitleaks), dependências vulneráveis
6. **Documentação** — verifica se CHANGELOG, README, docs foram atualizados

O subagent deve:
- Clonar/fetch do PR
- Identificar arquivos alterados
- Para cada arquivo `.md` em `docs/spec/`, `docs/plans/`, validar com `trama validate`
- Para cada arquivo `.py`, rodar `ruff`, `mypy`, `pytest` relacionados
- Verificar se há testes para novas RN (`test_rnXXX_*`)
- Reportar: Aprovado / Alterações necessárias / Bloqueado
- Opcional: postar comentário no PR via GitHub API

## Entrada Esperada
- Número do PR (`--pr` ou `--pr-number`)
- Ou URL do PR
- Ou diff local (`--diff`)
- Opcional: `--post-comment` para postar resultado no GitHub

## Saída Esperada
- Relatório no console:
  ```
  === PR Review: #42 ===
  ✅ Contratos válidos (3 arquivos)
  ✅ Testes passam (12/12)
  ✅ Linting limpo (ruff, mypy)
  ⚠️ RN-08 sem teste correspondente (esperado: test_rn08_limite_entre_1_e_50)
  ⚠️ CHANGELOG não atualizado
  📋 Status: ALTERAÇÕES NECESSÁRIAS
  ```
- Código de saída: 0 (aprovado), 1 (alterações necessárias), 2 (bloqueado)

## Exemplo de Uso

```bash
# Revisar PR #42
uv run --project tools/trama python -m trama.agents.pr_reviewer --pr 42

# Revisar diff local
uv run --project tools/trama python -m trama.agents.pr_reviewer --diff ./changes.patch

# Saída esperada:
# === PR Review: #42 ===
# Arquivos alterados: 5
# - docs/spec/001-sistema.md
# - app/models/column.py
# - tests/test_column.py
# - docs/plans/001-sistema.md
# - CHANGELOG.md
#
# ✅ Contratos válidos (2 specs/plans)
# ✅ Testes passam (15/15)
# ✅ Linting limpo
# ✅ Cobertura RN: RN-07, RN-08 testadas
# ✅ Documentação atualizada
# 📋 Status: APROVADO
```

## Dependências
- `tools/trama/src/trama/contracts/` — validadores Pydantic
- `tools/trama/src/trama/cli.py` — comando `trama validate`
- `gh` CLI (opcional, para postar comentários)
- `ruff`, `mypy`, `pytest`, `gitleaks` — já no `make check`

## Integração com GitHub Actions

Pode ser chamado no workflow `.github/workflows/check.yml`:

```yaml
- name: PR Auto Review
  if: github.event_name == 'pull_request'
  run: |
    uv run --project tools/trama python -m trama.agents.pr_reviewer --pr ${{ github.event.number }} --post-comment
```

## Notas
- No ambiente Windows nativo, execução via `uv run --project tools/trama`
- O subagent deve ser leve e rápido (< 60s para PRs pequenos)
- Pode ser estendido com checks customizados por projeto
- Logs detalhados em `.trama/agents/logs/pr_review_<timestamp>.log`

## Próximos Passos
- T-16: Integrar todos os skills em `trama init` workflow completo
- Adicionar suporte a revisão de arquitetura (ADRs)
- Adicionar verificação de breaking changes em APIs
