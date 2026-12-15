---
name: trama-revisar
description: Revisa um PR ou diff de tarefa por arquitetura e segurança, gerando relatório em docs/reviews/<ID>.md. Use depois de implementar uma tarefa e antes de abrir o PR.
disable-model-invocation: true
argument-hint: "[ID da tarefa]"
allowed-tools: Bash(uv run trama revisar *), Bash(uv run trama task show *)
---

!`uv run trama task show $0`

1. Se a tarefa não estiver em "Fazendo", pare e diga o que falta para começar.
2. Rode `uv run trama revisar $0` para revisar o diff da branch da tarefa.
3. O comando escreve `docs/reviews/<ID>.md` com três níveis: **bloqueia**, **corrigir**, **sugestão**.
4. Se houver achado "bloqueia", não siga para o PR: corrija primeiro e peça nova revisão.
5. Se não houver bloqueio, reúna os achados "corrigir" e "sugestão" e apresente ao aprovador antes de seguir para `/trama-publicar`.

Checklist de segurança aplicado a todos os achados:
- Entrada validada nas views (schemas Pydantic, nunca confiar no corpo bruto)
- Autorização checada no service (quem pode fazer o quê)
- Nenhum SQL montado com texto do usuário (sempre parâmetros)
- Nenhum segredo em log, erro ou resposta
- Erros sem stack trace para o cliente
- Dependência nova justificada em uma linha no PR

Resultado esperado:
- Arquivo docs/reviews/<ID>.md com a seção "# Revisão de <ID>"
- Tabela de achados: nível, arquivo, linha, descrição, ação
- Linha final: "VEREDITO: aprovado para PR" ou "VEREDITO: bloqueado — corrigir antes de publicar"
