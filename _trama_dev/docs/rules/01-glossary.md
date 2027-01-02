## 1. Glossário

| Termo | Definição |
|---|---|
| Repositório base | O repositório `trama`, marcado como template no GitHub. Tem skills, subagentes, hooks, templates de texto e o CLI. Não tem código de aplicação (RN-103). |
| Scaffold | Cópia do repositório base feita para um produto. Guarda o processo: specs, planos, ADRs, aprovações, quadro, revisões e memória. |
| App | Repositório do código do produto. Fica na pasta `app/` do scaffold, com git próprio (RN-102). |
| Começo | Forma de iniciar um produto: `NEW_PRODUCT` (produto novo) ou `ADOPTION` (projeto existente sem IA). |
| Skill | Pasta com um `SKILL.md` no padrão Agent Skills. Diz o que fazer numa etapa. |
| Subagente | Agente com contexto, ferramentas e modelo próprios, definido em `.claude/agents/`. Diz quem faz. |
| Hook | Script que o Claude Code roda em pontos do ciclo da sessão. Garante o que não pode depender do modelo. |
| Guarda portátil | Checagem que repete a regra de um hook fora do Claude Code: no pre-commit do git e no CI. |
| Portão | Ponto em que o fluxo só segue com aprovação humana: spec, plano e PR. |
| Aprovação | Arquivo em `.trama/approvals/` que registra quem aprovou qual documento, quando e com qual hash. |
| Spec | Conjunto de `docs/spec/`: briefing, objetivos, regras de negócio do projeto e fora de escopo. |
| RN do projeto | Regra de negócio do produto que a Trama ajuda a construir, numerada dentro de cada scaffold. Não confundir com as RN deste arquivo. |
| Plano | Arquivo `docs/plans/NNN-slug.md` com as tarefas de uma entrega. |
| Tarefa | Unidade de trabalho de uma sessão: uma camada, uma branch, um PR. ID `T-NNN-k`. |
| Escopo | Lista de caminhos (globs) que uma tarefa pode editar no app. |
| Cartão | Item do quadro que representa uma tarefa. |
| Quadro | Arquivo `.trama/board.json` com colunas e cartões. |
| Contrato de camadas | Regra de dependência entre camadas do app (import-linter, dependency-cruiser) gerada pela skill de arquitetura e checada no CI do app. |
| Suposição | Resposta que a skill escolheu sem humano na sessão. Fica marcada como `DEFAULT` ("Padrão — revisar"). |
