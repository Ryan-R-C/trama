## 2. Types and states

### 2.1 Approval type

| Value | Approved document | Gate |
|---|---|---|
| `SPEC` | The files in `docs/spec/` (hash of the set) | 1 |
| `PLAN` | One file in `docs/plans/` | 2 |
| `PR` | One app PR (hash of the head commit) | 3 |

### 2.2 Approval source

| Value | When |
|---|---|
| `LOCAL` | You approved on your machine, through the CLI, in your own terminal (RN-503, RN-504). (Changed on 2026-12-19: it used to say "through the `trama-approve` skill or the CLI".) |
| `GITHUB_LABEL` | A maintainer put the `trama:approved` label on GitHub (RN-508). |
| `RUNNER` | You approved through the dashboard of the self-hosted runner (phase 3). |

### 2.3 Board columns and transitions

| From | To | Requires |
|---|---|---|
| `Ideas` | `Spec` | `docs/spec/00-briefing.md` exists |
| `Spec` | `Plan` | A valid `SPEC` approval |
| `Plan` | `Approved` | A valid `PLAN` approval of the task's plan |
| `Approved` | `In Progress` | The task's branch exists in the app |
| `In Progress` | `Review` | The app's check is green and a PR is open |
| `Review` | `Done` | PR merged |
| `Review` | `In Progress` | A review with a `BLOCKER` finding, or a PR with a change request |

Each column's label appears in the `DOCS_LANGUAGE` language (in pt-BR: Ideias, Spec, Plano, Aprovado, Fazendo, Revisão, Feito) [Q 6.2]. No other transition exists (RN-603). (Changed on 2027-01-02, owner's decision: the columns are written with the names the code uses; they were `IDEAS`, `SPEC`, `PLAN`, `APPROVED`, `DOING`, `REVIEW` and `DONE`.)

### 2.4 Goal priority

`HIGH`, `MEDIUM`, `LOW` [Q 3.4].

### 2.5 Review finding severity

| Value | Meaning | Effect |
|---|---|---|
| `BLOCKER` | Breaks a project RN, the layer contract or security | Prevents publishing (RN-606) |
| `FIX` | A likely bug or a missing test | Must be fixed or justified in the PR |
| `SUGGESTION` | An improvement | Blocks nothing |

### 2.6 Layer

Each app's layer contract defines the layers. When the stack follows MVC, the default values are `CONTROLLER`, `SERVICE`, `REPOSITORY`, `MODEL` and `VIEW`, with dependencies only in that direction and `VIEW` used only by `CONTROLLER` (RN-307).

### 2.7 Source of an answer in the spec

`USER` (you answered) or `DEFAULT` (the skill's assumption, shown as "Padrão — revisar", default, to be reviewed) (RN-306).
