name: trama-implementar
description: Guides task implementation from a plan, tracking progress and ensuring all acceptance criteria are met. Use when someone asks to implement a plan or track task progress.
argument-hint: "[plan|path]"
disable-model-invocation: true
allowed-tools: Read Write Grep Glob Bash(uv run --project tools/trama Trama board move *), Bash(uv run --project tools/trama Trama validate *), Bash(uv run --project tools/trama Trama review *), Bash(uv run --project tools/trama Trama task show *)

## Available commands

1. **board move** - Move a card between columns: `uv run --project tools/trama Trama board move <card_id> <target_column>`

2. **validate** - Validate a plan or spec: `uv run --project tools/trama Trama validate plan <plan>` or `uv run --project tools/trama Trama validate spec <file>`

3. **review run** - Run a task review: `uv run --project tools/trama Trama review <task_id>`

4. **review show** - Show review status: `uv run --project tools/trama Trama review <task_id> --help`

## Implementation flow

1. Read the generated plan (`trama plan new --spec "..."`)
2. Check if the plan passes validation (`trama validate plan <plan>`)
3. Iterate through tasks, moving cards and validating progress
4. Finally, review with `trama review <task_id> --help` to confirm completion