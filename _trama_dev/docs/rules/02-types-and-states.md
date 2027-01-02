## 2. Tipos e estados

### 2.1 Tipo de aprovação

| Valor | Documento aprovado | Portão |
|---|---|---|
| `SPEC` | Arquivos de `docs/spec/` (hash do conjunto) | 1 |
| `PLAN` | Um arquivo de `docs/plans/` | 2 |
| `PR` | Um PR do app (hash do commit de cabeça) | 3 |

### 2.2 Origem da aprovação

| Valor | Quando |
|---|---|
| `LOCAL` | Você aprovou na sua máquina, pelo CLI, no seu próprio terminal (RN-503, RN-504). (Mudado em 19/12/2026: antes dizia "pela skill `trama-approve` ou pelo CLI".) |
| `GITHUB_LABEL` | Um mantenedor pôs o rótulo `trama:approved` no GitHub (RN-508). |
| `RUNNER` | Você aprovou pelo painel do runner próprio (fase 3). |

### 2.3 Colunas do quadro e transições

| De | Para | Exige |
|---|---|---|
| `IDEAS` | `SPEC` | `docs/spec/00-briefing.md` existe |
| `SPEC` | `PLAN` | Aprovação `SPEC` válida |
| `PLAN` | `APPROVED` | Aprovação `PLAN` válida do plano da tarefa |
| `APPROVED` | `DOING` | Branch da tarefa existe no app |
| `DOING` | `REVIEW` | Checagem do app verde e PR aberto |
| `REVIEW` | `DONE` | PR mesclado |
| `REVIEW` | `DOING` | Revisão com achado `BLOCKER` ou PR com pedido de mudança |

O rótulo de cada coluna aparece no idioma `DOCS_LANGUAGE` (em pt-BR: Ideias, Spec, Plano, Aprovado, Fazendo, Revisão, Feito) [Q 6.2]. Nenhuma outra transição existe (RN-603).

### 2.4 Prioridade de objetivo

`HIGH`, `MEDIUM`, `LOW` [Q 3.4].

### 2.5 Severidade de achado de revisão

| Valor | Significa | Efeito |
|---|---|---|
| `BLOCKER` | Viola RN do projeto, contrato de camadas ou segurança | Impede a publicação (RN-606) |
| `FIX` | Bug provável ou teste faltando | Deve ser corrigido ou justificado no PR |
| `SUGGESTION` | Melhoria | Não impede nada |

### 2.6 Camada

O contrato de camadas de cada app define as camadas. Quando a stack segue MVC, os valores padrão são `CONTROLLER`, `SERVICE`, `REPOSITORY`, `MODEL` e `VIEW`, com dependência só nesse sentido e `VIEW` usada só por `CONTROLLER` (RN-307).

### 2.7 Origem de uma resposta na spec

`USER` (você respondeu) ou `DEFAULT` (suposição da skill, exibida como "Padrão — revisar") (RN-306).
