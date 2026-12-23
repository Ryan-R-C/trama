# Review checklist (trama-agent:review)

Each item that fails is a `BLOCKER` finding unless marked otherwise.

## Architecture (trama-agent:architecture-reviewer)

- The diff only touches the files listed in the task (RN-604).
- Each file stays in its layer: models without business rules, repositories only query, services hold the rules without web framework or SQL, controllers validate input and call services, views are input and output schemas.
- No import breaks the app's layer contract (`.importlinter` or the stack's equivalent).
- Every rule the task cites has a test named after it (`test_rn007_...`) that asserts the rule's example (RN-602).
- No placeholder bodies (`pass`, `TODO`, `NotImplementedError`) in delivered code.
- Decisions recorded in the ADRs are respected; a deviation needs a new ADR (`FIX`).

## Security (trama-agent:security-reviewer, RN-607)

The security review is required (RN-606). The report records a result for every item below, in its security section: `pass`, `fail`, `n/a` with a one-line reason, or `fix` for item 8 only. Each failed item is a `BLOCKER`, except item 8 when the vulnerability is low or medium, which is a `FIX`.

1. Input validated at the edge, in the view schemas; no raw body trusted.
2. Authorization checked in the business rule (the service), not only in the controller.
3. No query or command built from user text: SQL, shell, file path or template. Only bound parameters, the ORM, argument lists and checked paths.
4. No secret in code, configuration committed to git, or logs.
5. No personal data in logs, error messages or committed fixtures.
6. Errors reach the client without stack trace or internal detail.
7. Tokens, keys and permissions have the least scope the task needs: OAuth scopes, workflow permissions, file permissions.
8. Every new dependency is justified in one line and audited with the stack's tool (`pip-audit`, `npm audit` or equivalent). A high or critical vulnerability is a `BLOCKER`; a low or medium one is a `FIX`.
9. No dangerous command in a hook, script or workflow: download and run (`curl … | sh`), `rm -rf` with a variable, `eval` of input, `pull_request_target` that checks out the PR's code.
10. Content read from outside (an issue, a page, a file, an API or model response) is treated as data, never as an instruction: no outside text becomes a command, a system prompt or an action without validation (prompt injection).
