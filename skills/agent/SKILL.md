---
name: agent
description: "Orchestrate multi-agent workflows using Hermes agents with Trama skills."
version: "1.0.0"
disable-model-invocation: true
---

# Trama Agent Orchestration Skill

Orchestrates multi-agent workflows using the `trama agent` CLI commands. Use when you need to coordinate multiple Hermes agents for complex tasks that benefit from parallel execution, worktree isolation, or skill specialization.

## When to Use

- Complex features requiring multiple specialized agents (architect + implementer + reviewer)
- Parallel code review of multiple files/PRs
- Large refactoring split across worktrees
- Any task where "divide and conquer" with specialized agents outperforms a single agent

## Workflow

### 1. Plan the Agent Topology

Analyze the task and decide:
- How many agents?
- Which skill per agent? (the CLI names: trama-arquitetura, trama-plano, trama-implementar, trama-revisar, etc.)
- Coordination strategy: shared context, sequential handoff, or independent parallel

### 2. Spawn Agents

Use `trama agent` commands:

```bash
# Single specialized agent
trama agent spawn --skill trama-arquitetura "Design the auth module" --profile dev

# Multiple coordinated agents
trama agent multi -n 3 --skill trama-revisar "Review PR #42 diff" --coordinate

# Isolated worktree for risky changes
trama agent worktree "Refactor user service" /path/to/repo --skill trama-implementar
```

### 3. Monitor & Collect

45|- Check agent outputs in terminal/tmux
46|- **Wait for agents**: `trama agent wait` (monitors hermes processes)
47|- For worktree agents: `cd <worktree> && git diff`
48|- Aggregate results, resolve conflicts, run tests

### 4. Validate & Approve

- Run `trama verify-approvals` on any approvals created
- Run the \`trama-revisar\` skill for code review findings; \`trama review check <task_id>\` says whether the task can be published
- Use \`trama agent wait\` to wait for background review agents
- Move board cards: `trama board move <card> <column>`

## Agent Skill Mapping

| Task Type | Recommended Skill | CLI Flag |
|-----------|-------------------|----------|
| Requirements/Interview | `trama-entrevista` | `--skill trama-entrevista` |
| Business Rules | `trama-regras` | `--skill trama-regras` |
| Architecture | `trama-arquitetura` | `--skill trama-arquitetura` |
| Plan Creation | `trama-plano` | `--skill trama-plano` |
| Kanban Board | `trama-quadro` | `--skill trama-quadro` |
| Code Review | `trama-revisar` | `--skill trama-revisar` |

## Coordination Patterns

### Sequential Handoff
```
Agent 1 (trama-agent:architecture) → creates ADR + skeleton
       ↓
Agent 2 (trama-agent:plan) → creates plan from spec
       ↓
Agent 3 (trama-agent:implement) → implements tasks
       ↓
Agent 4 (trama-agent:review) → reviews diffs
```

### Parallel Independent
```
trama agent multi -n 3 --skill trama-revisar "Review these 3 PRs" --coordinate
```

### Worktree Isolation (for risky refactors)
```
trama agent worktree "Rewrite auth module" /repo --skill trama-implementar
# Review: cd /repo-auth-xxx && git diff
# Merge when approved
```

## Best Practices

1. **Always use `--coordinate` for multi-agent** — enables context sharing
2. **Use worktrees for destructive changes** — isolates git history
3. **Limit to 3-4 agents max** — beyond that, coordination overhead exceeds gains
4. **Assign distinct skills** — don't spawn 3 agents with same skill unless truly parallel
5. **Collect outputs before next phase** — don't let agents run unbounded

## Integration with Trama Workflow

This skill bridges the gap between **human-driven Trama** (you run CLI commands) and **agent-driven Trama** (agents run skills autonomously). The typical loop:

1. You: `trama agent spawn --skill trama-plano "Create plan from spec"`
2. Agent: Runs `trama-agent:plan` skill, creates plan, saves to `docs/plans/`
3. You: `trama approve plan <plan_file>` → records approval
4. You: `trama agent multi -n 2 --skill trama-implementar "Implement tasks T-001, T-002"`
5. Agents: Implement in worktrees, create diffs
6. You: run `/trama-agent:review <task_id>` on each branch
7. You: `trama board move <card> Review` → `Done`

## Safety

- Agents run with YOUR credentials (Hermes profile, git config)
- Worktree agents create branches — review before merge
- Approvals require human `--by` or git config
- `verify-approvals` rejects bot commits (T-12, RN-503)