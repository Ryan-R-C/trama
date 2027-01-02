## 6. Plan

**RN-401 — Precondition.** `trama-plan` MUST NOT create a plan without a valid `SPEC` approval.

**RN-402 — Task size.** [Q 3.5] Each task MUST touch one layer and up to `MAX_FILES_PER_TASK` files, tests included.

**RN-403 — RNs and tests per task.** Each task MUST cite the project RNs that it implements and name one test for each of them.

**RN-404 — Order.** [Q 3.6] Tasks MUST be ordered by priority and, within the same priority, by the dependency between layers.

**RN-405 — Priority challenge.** For each `HIGH` goal, the plan MUST include a line that justifies the priority. If the goal looks secondary, the skill MUST say why and ask before going on (or, with no human, record it as `DEFAULT`).

**RN-406 — Task scope.** The `files` field MUST list exactly the paths that the task may edit in the app, relative to `app/`. It is the scope that the hooks and the guards enforce (RN-702, RN-708).

**RN-407 — Valid plan.** The plan MUST pass `trama validate` before its approval is requested.

**RN-408 — Cards.** When a plan is created, the CLI MUST create one card per task in the `Plan` column.
