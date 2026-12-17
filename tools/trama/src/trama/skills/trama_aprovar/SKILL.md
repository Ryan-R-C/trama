---
name: trama-aprovar
description: Records the human approval of a spec, a plan, or a PR.
disable-model-invocation: true
argument-hint: "[spec|plan|pr] [path]"
allowed-tools: Bash(uv run trama approve *), Bash(uv run trama review run *), Bash(uv run trama review show *), Bash(uv run trama board move *), Bash(uv run trama validate *)
---

Record output:

!`uv run trama approve $ARGUMENTS`

Show the output above in one sentence. If there is an error, say what is missing and do not try to approve another way.

`trama approve` takes the approver name from `git config` (or `$TRAMA_APPROVED_BY`). If the sandbox or a rule blocks the command, run `uv run trama approve plan <path>` in your own terminal; the result is the same.

Editing the document invalidates the approval (the hash changes) and `trama verify-approvals` fails on an approval created by a bot commit.