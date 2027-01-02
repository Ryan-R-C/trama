# Questões de produto — Trama

Decisões fechadas em 10/12/2026. Documento completo, com a aba "Questões detalhadas": https://claude.ai/artifact/FDHULDGFc7ghjAdbyLFSfy

## Decisões bloqueantes

| # | Decisão | Escolha |
|---|---|---|
| 1 | Nome | Trama |
| 2 | Repositórios por produto | Dois, ambos públicos: scaffold (processo) e app (código, na pasta `app/` do scaffold) |
| 3 | Piloto de projeto existente | `react_sales_app` |
| 4 | CLI e hooks | Python com uv; hooks só com a biblioteca padrão |
| 5 | Preset de código | Nenhum: o repositório base só tem skills, subagentes, hooks, templates e CLI |
| 6 | Camadas MVC | A skill de arquitetura gera o contrato da stack escolhida (import-linter, dependency-cruiser) e o liga ao CI do app |
| 7 | Quadro | `.trama/board.json` no scaffold |
| 8 | Quem aprova | Só você; no GitHub, mantenedores |
| 9 | Ferramentas | Claude Code na fase 1; Codex e GitHub Copilot na fase 2 |
| 10 | Servidor | GitHub Actions primeiro; runner próprio depois |
| 11 | Idioma e licença | Skills, CLI, código, README e AGENTS.md em inglês; MIT |

## Como ler a aba "Questões detalhadas"

- **Você:** decidido por você.
- **Padrão — revisar:** resposta recomendada, valendo até você mudar.
- **Em aberto:** precisa de resposta antes da tarefa que depende dela.

## Em aberto

- [Q 1.3] Conta e nome do repositório base (proposta: `Ryan-R-C/trama`). Bloqueia a T-28.
- [Q 9.5] Stack do piloto de produto novo (proposta: Python com FastAPI e PostgreSQL). Bloqueia a T-27.

## Arquivos que saem daqui

- `_trama_dev/docs/rules/`: especificação com as RN, um arquivo por área.
- `_trama_dev/CLAUDE.md`: instruções para desenvolver a Trama no Claude Code.
- `_trama_dev/docs/roadmap.md`: cópia da aba "Execução no Claude Code".
