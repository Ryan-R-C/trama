# Board, approvals and hooks

How a task moves from an idea to a merged pull request, drawn from the code. The rules behind each arrow are in `_trama_dev/docs/rules/` (section 2.3 in `02-types-and-states.md`, and RN-501 to RN-509, RN-603, RN-701 to RN-706). When a diagram and the code disagree, the code and the rules win: fix the diagram in the same PR.

## Board states

Source: `tools/trama/src/trama/board.py` (`TRANSITIONS`, `BACKWARD`) and `tools/trama/src/trama/contracts/board.py`. A card moves only through `trama board move`, one step at a time; a move outside this table is refused with the missing requirement in the message.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Ideas
    Ideas --> Spec: briefing in docs/spec/00-briefing.md
    Spec --> Plan: valid spec approval (gate 1)
    Plan --> Approved: valid plan approval (gate 2)
    Approved --> InProgress: branch with the task ID exists
    InProgress --> Review: make check green and PR open
    Review --> Done: PR merged (gate 3)
    Review --> InProgress: BLOCKER finding or change request
    Done --> [*]
    InProgress: In Progress
```

The board labels in the code (`Ideas`, `Spec`, `Plan`, `Approved`, `In Progress`, `Review`, `Done`) are the English labels of the values in section 2.3 of the rules (`IDEAS` … `DOING` … `DONE`).

## Recording and checking an approval

Source: `tools/trama/src/trama/approvals.py` (`record_approval`, `latest_valid_approval`, `verify_approvals`) and `hooks/scope_guard.py`.

```mermaid
sequenceDiagram
    actor Owner as Owner (own terminal)
    participant CLI as trama approve
    participant Store as .trama/approvals/
    participant Next as Next step (board move, scope_guard)
    participant CI as Product CI (trama verify-approvals)

    Owner->>CLI: trama approve spec | plan | pr <document>
    alt TRAMA_AGENT is set
        CLI-->>Owner: refused: agents never approve (RN-509)
    else a person runs it
        CLI->>CLI: normalize the document (RN-203) and hash it with SHA-256
        CLI->>Store: write a new file <type>-<doc>-<date>.json<br/>(hash, approver, origin, time; plan: task scopes)
    end
    Next->>Store: latest approval of that type
    Store-->>Next: valid only if its hash matches the document now
    CI->>Store: every approval: document inside the repo,<br/>hash still matches, last commit author is not a bot
    CI-->>Owner: problems listed, or green
```

Approvals are never edited: each one is a new file, and a changed document simply has no valid approval until a person approves it again.

## Hooks around a Claude Code session

Source: `hooks/hooks.json`. Each hook exits 0 to allow and 2 to block, with the reason on stderr.

```mermaid
sequenceDiagram
    participant S as Claude Code session
    participant H as trama-agent hooks

    S->>H: SessionStart (startup, clear, compact)
    H-->>S: session-start loads the using-trama entry skill (RN-911)
    S->>H: PreToolUse Edit / Write
    H-->>S: scope_guard: block edits outside the approved task scope
    S->>H: PreToolUse Read / Edit / Write / Bash
    H-->>S: secrets_guard: block .env, keys and other secrets
    S->>H: PostToolUse Edit / Write
    H-->>S: formatter: format the edited file
    S->>H: Stop
    H-->>S: final_check: keep the turn going while the checks fail, up to 3 tries (RN-705)
```

`hooks/validate_board_transition.py` is not registered in `hooks/hooks.json`, and its transition table (in Portuguese) differs from `board.py`: it allows Plano → Fazendo and Aprovado → Feito. The board rules are enforced by `trama board move`, not by that file.
