---
name: trama-projetos
description: Manage project grouping of chats, assign uncategorized to General.
disable-model-invocation: true
argument-hint: "[list|create|assign|files]"
allowed-tools: Bash(uv run trama project *)
---

`uv run trama project $ARGUMENTS`

Show projects and their assigned chats. If a chat has no subject, it's assigned to "Geral" (General) project.

## Commands:
- `uv run trama project list` - Show all projects and their chats
- `uv run trama project create <name>` - Create a new project
- `uv run trama project assign <chat_id> <project>` - Assign chat to project
- `uv run trama project files <project>` - List files in project
- `uv run trama project generalize` - Move all chats without subject to General