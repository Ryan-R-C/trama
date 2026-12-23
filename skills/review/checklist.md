# Review checklist (trama-revisar)

Each item that fails is a `BLOCKER` finding unless marked otherwise.

## Architecture (trama-agent:architecture-reviewer)

- The diff only touches the files listed in the task (RN-604).
- Each file stays in its layer: models without business rules, repositories only query, services hold the rules without web framework or SQL, controllers validate input and call services, views are input and output schemas.
- No import breaks the app's layer contract (`.importlinter` or the stack's equivalent).
- Every rule the task cites has a test named after it (`test_rn007_...`) that asserts the rule's example (RN-602).
- No placeholder bodies (`pass`, `TODO`, `NotImplementedError`) in delivered code.
- Decisions recorded in the ADRs are respected; a deviation needs a new ADR (`FIX`).

## Security (trama-agent:security-reviewer, RN-607)

- Input validated at the edge, in the view schemas; no raw body trusted.
- Authorization checked in the service, where the rule lives, not only in the controller.
- No query built from user text; only bound parameters or the ORM.
- No secret in code, configuration committed to git, or logs.
- Errors reach the client without stack trace or internal detail.
- Every new dependency is justified in one line (`FIX` when the reason is missing).
