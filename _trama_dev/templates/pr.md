# Template de Pull Request

## PR-XXX: Descrição Curta da Feature/Story

### Descrição
- **Objetivo:** 
- **Tipo de alteração:** `feat` | `fix` | `docs` | `refactor` | `test` | `chore`
- **Sprints/Iteração:** 
- **Problema resolvido:** 

### Mudanças
- **Arquivos modificados:**
  - `caminho/do/arquivo.py` - Descrição da mudança
  - `caminho/outro.py` - Descrição da mudança
- **Novos arquivos:**
  - `caminho/novo.py` - Descrição

### Checklist (preenchido antes do merge)
- [ ] `make check` passa 100% (ruff, mypy, pytest, import-linter, gitleaks)
- [ ] Documentação atualizada (se applicable)
- [ ] Testes unitários novos/addicionados e passando
- [ ] Código revisado por pelo menos 1 outro desenvolvedor
- [ ] Sem segredos expostos (validado por gitleaks)
- [ ] Commit messages seguem Conventional Commits
- [ ] CHANGELOG atualizado (se houver mudança de comportamento visível)

### Tipos de mudança (`Conventional Commits`)
- **`feat`:** Nova funcionalidade para o usuário
- **`fix`: ** Correção de bug
- **`docs`:** Apenas alterações de documentação
- **`refactor`:** Refatoração de código que não corrige bug nem adiciona feature
- **`test`:** Adição de testes faltantes ou correção de testes existentes
- **`chore`:** Atualização de tarefas auxiliares (dependencies, config, etc.)

### Links Relacionados
- **Issue:** `https://github.com/Ryan-R-C/trama/issues/XXX`
- **Spec:** `docs/spec/NNN-breve-nome.md`
- **Plano:** `docs/plans/NNN-slug.md`
- **ADR(s):** `adr/NNN-titulo.md`

---

## Instruções de Uso

1. Numeração sequencial: PR-001, PR-002, ... (conforme ordem de criação).
2. Preencher o checklist **após** a implementação e **antes** de abrir o PR no GitHub.
3. O campo `Tipo de alteração` deve seguir a convenção Conventional Commits.
4. Referenciar o spec/plano/ADR relacionado nos `Links Relacionados`.
5. Salvar como `.github/pull_template.md` (ou `PULL_REQUEST_TEMPLATE.md` na raiz do repo).
6. Garantir que `make check` passa antes de solicitar revisão.
