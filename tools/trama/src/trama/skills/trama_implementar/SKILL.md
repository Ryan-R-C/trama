---
name: trama-implementar
description: Implements tasks from a plan by generating file scaffolds. Use after planning to turn task IDs into physical files with proper MVC structure.
argument-hint: "[task ID]"
disable-model-invocation: true
allowed-tools: Bash(uv run --project tools/trama Trama implement *), Bash(uv run --project tools/trama Trama task show *), Bash(uv run --project tools/trama Trama board move *), Bash(uv run --project tools/trama Trama validate *), Bash(uv run --project tools/trama Trama review run *), Bash(uv run --project tools/trama Trama review show *), Read, Glob
---

1. Load the plan file from `docs/plans/<spec-name>.json`. If not found, list available plans with `trama plan list`.

2. Parse the plan and find the task with `uv run --project tools/trama Trama task show $0`. If the task is not found, stop and explain what's missing.

3. Check if files already exist (from previous implementation). If so, confirm with user before overwriting.

4. Run `uv run --project tools/trama Trama implement task $0` to create the scaffolded files:
   - Model layer: Pydantic models with field definitions
   - Repository layer: Data access classes (placeholder for now)
   - Service layer: Business logic classes  
   - Controller layer: FastAPI routers with endpoints
   - View layer: Template placeholders

5. Each file follows the naming convention:
   - `{slug}.py` for models, repos, services, controllers
   - `test_{slug}.py` for tests in parallel

6. Run `uv run --project tools/trama Trama validate` to check the plan state.

7. When task is implemented, move the card: `trama board move $0 In Progress` → `Implemented`

Expected result: Files created in the correct package structure matching the plan's file patterns.