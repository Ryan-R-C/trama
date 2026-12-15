---
name: trama-arquitetura
description: Escolhe o preset de arquitetura, lista entidades e integrações e registra cada decisão estrutural como uma ADR. Use quando a spec estiver aprovada e o projeto precisar da estrutura inicial (fastapi-mvc ou nextjs-app).
argument-hint: "[preset]"
allowed-tools: Read Write Grep Glob Bash(uv run trama *)
---

1. Escolha o preset (no MVP, `fastapi-mvc`): model/repository/service/controller/view, monolito. Registre a escolha na spec.
2. Liste as entidades principais e as relações — derivadas das regras de negócio (RN-NNN), não de telas.
3. Liste as integrações externas (APIs, mensageria, banco) e onde roda / como faz deploy.
4. Grave **uma ADR por decisão que tenha alternativa real** em `docs/adr/NNN-titulo.md` (contexto, decisão, consequências). ADR é imutável; mudar = novo ADR que substitui o anterior.
5. Atualize a seção de comandos do `AGENTS.md` do projeto.
6. Crie a estrutura de diretórios do preset.

Não escreve código de negócio: a arquitetura vira contrato quando o preset gera o `pyproject.toml`/`package.json` (T-19).
