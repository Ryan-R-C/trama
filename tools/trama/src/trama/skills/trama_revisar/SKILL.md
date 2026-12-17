---
name: trama-revisar
description: Reviews a PR or task diff for architecture and security, generating a report in docs/reviews/<ID>.md. Use after implementing a task and before opening the PR.
disable-model-invocation: true
argument-hint: "[task ID]"
allowed-tools: Bash(uv run --project tools/trama Trama review run *), Bash(uv run --project tools/trama Trama review show *), Bash(uv run --project tools/trama Trama task show *), Read, Glob
---

!`uv run --project tools/trama Trama task show $0`

1. If the task is not in "In Progress", stop and say what is missing to start.
2. Run `uv run --project tools/trama Trama review run $0` to review the task branch diff.
3. View the report with `uv run --project tools/trama Trama review show $0` to see the findings.
4. If there is a "block" finding, do not move to the PR: fix first and ask for a new review.
5. If there are no blocks, gather the "fix" and "suggestion" findings and present them to the approver before moving to `/trama-publicar`.

Security checklist applied to all findings:
- Input validated in views (Pydantic schemas, never trust the raw body)
- Authorization checked in the service (who can do what)
- No SQL assembled from user text (always parameters)
- No secrets in logs, errors, or responses
- Errors without stack trace for the client
- New dependency justified in one line in the PR

Expected result:
- File docs/reviews/<ID>.md with the "# Review of <ID>" section
- Findings table: level, file, line, description, action
- Final line: "VERDICT: approved for PR" or "VERDICT: blocked — fix before publishing"