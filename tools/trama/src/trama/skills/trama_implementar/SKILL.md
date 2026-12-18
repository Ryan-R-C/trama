---
name: trama-implementar
description: Implements one task of the approved plan in the app, tests first and only inside the task's files. Use after the plan is approved (gate 2), one task per branch.
argument-hint: "[task ID] [plan file]"
disable-model-invocation: true
allowed-tools: Read, Write, Edit, Glob, Grep, Bash(uv run trama task show *), Bash(uv run --project tools/trama trama task show *), Bash(uv run trama approvals status *), Bash(uv run --project tools/trama trama approvals status *), Bash(uv run trama board move *), Bash(uv run --project tools/trama trama board move *), Bash(git -C app status *), Bash(git -C app switch *), Bash(git -C app diff *), Bash(git -C app add *), Bash(git -C app commit *), Bash(make -C app check), Bash(make check)
---

!`uv run --project tools/trama trama task show $0 --plan $1`

The block above is the task: its layer, the only files you may touch, the acceptance criteria and the tests named after its rules. The code goes in `app/`, which has its own git (RN-102).

1. **Stop if the plan is not approved.** Run `uv run --project tools/trama trama approvals status plan`. If it is not valid, say what is missing and stop; approving is the human's step (gate 2), never yours.
2. **Branch and card.** In `app/`, switch to the task's branch `t-NNN-k-<slug>` (for `T-003-2` titled "Reject card over limit": `t-003-2-reject-card-over-limit`), creating it from the main branch if needed (RN-601). Move the card to In Progress with `uv run --project tools/trama trama board move $0 "In Progress"`; never edit `.trama/board.json` by hand (RN-603).
3. **Tests first (RN-602).** For each test in the task, write it in the task's test file, named after its rule (`test_rn007_rejects_card_over_limit`), asserting the acceptance criterion with the rule's example. Run the app's check and show that these tests fail for the right reason, not by an import or syntax error.
4. **Implement.** Write the smallest code that makes the tests pass, in the task's layer, following the app's layer order (model, repository, service, controller, view) and its import contract. No placeholder bodies (`pass`, `TODO`, `NotImplementedError`) in the code you deliver.
5. **Scope (RN-604).** Touch only the files the task lists. If the task cannot be done without another file, stop, say which file and why, and ask for a plan adjustment (`trama-plano`); never edit the approved plan.
6. **Check (RN-605).** Run the app's check: `check_command` from `.trama/config.toml` when it exists, otherwise `make -C app check`. Fix until it passes; do not skip or weaken a test to get green.
7. **Close.** Commit in `app/` with a Conventional Commits message that cites the task ID and its rules, summarize what changed and which rules are now tested, and suggest `/trama-revisar $0`.

Without a human in the session (server): when a decision is not in the spec or the plan, record it as `DEFAULT` ("to review") in the commit message and go on; never invent a requirement.

Expected result: one commit on the task's branch in `app/`, with the rule-named tests that failed first and now pass, only the task's files changed, and the app's check green.
