# Skill: trama-entrevista

## Trigger
> Use quando precisar gerar specs, planos ou documentos a partir de gravações de reuniões, transcrições ou anotações soltas.

## Comportamento
O skill `trama-entrevista` recebe entrada de áudio/texto e produz:
1. **Briefing estruturado** no formato `docs/spec/NNN-breve-nome.md`.
2. **Regras de negócio** no formato `docs/spec/NNN-regras.md`.
3. **Plano de implementação** no formato `docs/plans/NNN-slug.md`.
4. **Tabela de decisões** (ADRs) no formato `docs/adr/NNN-titulo.md`.

O skill deve:
- Lir a transcrição (arquivo de texto ou referência a gravação).
- Extrair entidades: objetivos, público, prazo, suspeições, regras de negócio, fora de escopo.
- Gerar arquivos markdown nos respectivos templates (já criados em T-07).
- Validar cada saída com `trama validate spec <arquivo>` e `trama validate plan <arquivo>`.
- Retornar erros de formatação ou dados ausentes.

## Entrada Esperada
- Caminho para arquivo de transcrição (`*.txt`, `*.md`, ou texto colado).
- Opcional: modelo de IA a ser usado para extração (Sonnet, Haiku, Gemini, etc.).

## Saída Esperada
- Um ou mais arquivos markdown salvos em `docs/spec/`, `docs/plans/`, `docs/adr/`.
- Relatório resumido no console com: quantos arquivos gerados, quais gaps foram detectados, e quais precisam de revisão humana.

## Exemplo de Uso

```bash
trama entrevista --transcricao docs/interviews/sprint-01.txt
```

Isso deveria gerar:
- `docs/spec/001-breve-nome.md` (briefing)
- `docs/spec/001-regras.md` (regras de negócio)
- `docs/plans/001-sistema.md` (plano de tarefas)

## Dependências
- `tools/trama/src/trama/contracts/` (já implantado na T-06).
- Templates de T-07 (briefing, objectives, rules, plan, adr, pr).
- Acesso a modelo de linguagem (configurado em `.claude/settings.json`).

## Notas
- No ambiente Windows nativo, o sandbox do Claude Code está desabilitado (`.claude/settings.json`), então a execução deve usar `uv run --project tools/trama`.
- Caso o skill precise de `bubblewrap`/`socat` (ambiente Linux/WSL2), adicionar fallback para execução direta no Windows.
