# Template de ADR (Architecture Decision Record)

## ADR-XXX: Título da Decisão de Arquitetura

### Contexto
- **Quando:** Data da decisão
- **Quem:** Responsável pela decisão
- **Qual o problema a ser resolvido:** 
- **Forças em jogo:** 

### Decisão
- **Decisão adotada:** 
- **Alternativas consideradas:** 
  - Alternativa 1: 
  - Alternativa 2: 
  - Alternativa 3: 

### Conseqüências
- **Consequências positivas:** 
- **Consequências negativas:** 
- **Manutenção:** 

### Tags
- `arquitetura` | `decisao` | `tecnica` | `tradeoff`

---

## Instruções de Uso

1. Numeração sequencial: ADR-001, ADR-002, ... (conforme ordem de criação).
2. Salvar em `docs/adr/NNN-titulo.md`.
3. Cada ADR deve ter pelo menos as seções **Contexto**, **Decisão** e **Conseqüências**.
4. Referenciar ADRs em specs e planos quando relevante (`see: ADR-001`).
5. Nunca apagar ADRs existentes; adicionar novas decisões como ADR-XYZ com `status: substituido` se necessário.
6. Validar formato frontmatter YAML se utilizado.

Exemplo de frontmatter opcional:
```yaml
---
id: ADR-001
title: "Escolha do banco de dados"
date: 2026-12-14
status: aceito
tags: [arquitetura, banco-dados]
---
```
