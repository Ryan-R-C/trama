---
name: trama-aprovar
description: Registra a aprovação humana de uma spec, de um plano ou de um PR.
disable-model-invocation: true
argument-hint: "[spec|plano|pr] [caminho]"
allowed-tools: Bash(uv run trama approve *)
---

Resultado do registro:

!`uv run trama approve $ARGUMENTS`

Mostre o resultado acima em uma frase. Se houver erro, diga o que falta e não tente aprovar de outro jeito.

O `trama approve` pega o nome do aprovador do `git config` (ou `$TRAMA_APPROVED_BY`). Se o sandbox ou uma regra bloquear o comando, rode `uv run trama approve plano <caminho>` no seu próprio terminal; o resultado é o mesmo.

Editar o documento invalida a aprovação (o hash muda) e `trama verify-approvals` falha em aprovação criada por commit de bot.
