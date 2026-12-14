---
name: trama-entrevista
description: Conduz a entrevista inicial de um projeto ou feature e grava briefing e objetivos em docs/spec/. Use quando alguém descrever uma ideia ou colar uma tarefa sem spec.
argument-hint: "[tema do projeto]"
allowed-tools: Read Write Grep Glob Bash(uv run trama *)
---

1. Se já existir `docs/spec/00-briefing.md`, leia e só complete as lacunas.
2. Grave o pedido original **sem reescrever** em `docs/spec/00-briefing.md`.
3. Pergunte em blocos de até 4 perguntas, com a recomendação como primeira opção: problema, público, objetivos em ordem, prazo, restrições.
4. Escreva `docs/spec/01-objetivos.md` pelo template `templates/objetivos.md`.
5. Liste as perguntas em aberto no fim do arquivo.
6. Mova o cartão para a coluna Spec com `uv run trama board move <cartao> Spec`.

Sem humano na sessão (servidor): não pergunte — grave a suposição marcada como "Padrão — revisar" e siga.
