# Template de Saída do Skill `trama-entrevista`

## Formato de Arquivos Gerados

### 1. Briefing (`docs/spec/NNN-breve-nome.md`)
Estrutura no template `briefing.md` (T-07), preenchido com:
- Título, data, solicitante, público, problema/contexto
- Objetivos em ordem de prioridade
- Prazo e suposições
- Fora de escopo

### 2. Regras de Negócio (`docs/spec/NNN-regras.md`)
Estrutura no template `rules.md` (T-07), com:
- RN-XXX identificadores sequenciais
- Regra, exemplo, teste esperado, origem
- Padrões comuns (RN-01 limite, RN-02 obrigatório, RN-03 formato)

### 3. Plano de Implementação (`docs/plans/NNN-slug.md`)
Estrutura no template `plan.md` (T-07), com:
- ID da tarefa, título, camada (model|repository|service|controller|view)
- Arquivos (com globs), aceites, testes
- Riscos identificados
- Checklist de conclusão

### 4. Decisões de Arquitetura (`docs/adr/NNN-titulo.md`)
Estrutura no template `adr.md` (T-07), com:
- Contexto (quando, quem, problema)
- Decisão adotada e alternativas
- Conseqüências positivas e negativas
- Tags

### 5. Template de PR (`/.github/pull_template.md`)
Estrutura no template `pr.md` (T-07), com:
- Descrição, tipo de alteração, checklist
- Mudanças (arquivos modificados/novos)
- Links relacionados (issue, spec, plano, ADRs)

---

## Fluxo de Execução Esperado

```bash
# 1. Fornecer transcrição
trama entrevista --transcricao docs/interviews/sprint-01.txt

# 2. Skill processa e gera:
#    - docs/spec/001-breve-nome.md
#    - docs/spec/001-regras.md
#    - docs/plans/001-sistema.md
#    - docs/adr/001-banco-dados.md (se houver decisão de arquitetura)

# 3. Validar automaticamente
trama validate spec docs/spec/001-breve-nome.md
trama validate rules docs/spec/001-regras.md
trama validate plan docs/plans/001-sistema.md

# 4. Relatório de gaps/human-in-the-loop
#    - "3 arquivos gerados, 1 gap de dados detectado (prazo não especificado)"
#    - "Todos os arquivos válidos. Revisão humana necessária para aprovação."
```

## Próximos Passos (T-09 em diante)
- Implementar validação real de saída contra contratos Pydantic.
- Criar skill `trama-regras` (T-09) para extração automática de RN de artefatos.
- Criar skill `trama-arquitetura` (T-10) para esqueleto fastapi-mvc + ADRs.
- Integrar com validador gitleaks em saída de texto.
