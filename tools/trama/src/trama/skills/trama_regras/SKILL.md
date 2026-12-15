---
name: trama-regras
description: Extrai regras de negócio de um briefing aprovado e as grava como RN-NNN com regra, exemplo, fonte e teste esperado. Use quando a spec tiver objetivos aprovados e alguém pedir para formalizar o comportamento.
argument-hint: "[caminho do briefing]"
allowed-tools: Read Write Grep Glob Bash(uv run trama *)
---

1. Leia os objetivos (`docs/spec/01-objetivos.md`) e o briefing.
2. Escreva uma RN por comportamento, no molde da seção de contratos (`RegraNegocio`): `id` RN-NN, `regra` em linguagem de negócio, `exemplo` concreto com valores, `teste_esperado` em snake_case, `origem` (entrevista/documento).
3. Separe o que fica fora de escopo em `docs/spec/03-fora-de-escopo.md` — como pergunta aberta, nunca como regra.
4. Quando duas leituras forem possíveis, pergunte antes de escrever. A fórmula é sempre métrica → processo → pessoas → tecnologia; bounded context explícito (o que está dentro e o que está fora).
5. Rode `uv run trama validate docs/spec` e corrija até passar.
6. Se faltar exemplo concreto ou fonte para uma RN, devolva a pergunta ao usuário em vez de inventar.

Sem humano na sessão: grave a suposição marcada como "Padrão — revisar" e siga.
