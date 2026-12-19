---
name: approve
description: Shows the human the exact terminal command that approves a spec, a plan, or a PR, and the current approval status. Use when the human asks how to approve a gate.
disable-model-invocation: true
argument-hint: "[spec|plan|pr] [path]"
allowed-tools: Bash(uv run --project tools/trama trama approvals status *)
---

This skill does not approve anything. The session's permissions deny `trama approve` (RN-509), so approval is typed by the human in their own terminal.

Current status of the gate:

!`uv run --project tools/trama trama approvals status $0`

Tell the human, in one or two sentences, whether the gate has a valid approval. If it does not, give this command for `$ARGUMENTS` (a path as the second argument; `spec`, `plan` or `pr` as the first), to run in their own terminal at the root of the scaffold:

```bash
uv run --project tools/trama trama approve <spec|plan|pr> <path>
```

Where the CLI is installed (outside the base repository), the command is `trama approve <spec|plan|pr> <path>`.

`trama approve` takes the approver name from `git config` (or `$TRAMA_APPROVED_BY`). Do not try to approve another way, and never write in `.trama/approvals/`.

Editing the document invalidates the approval (the hash changes) and `trama verify-approvals` fails on an approval created by a bot commit.
