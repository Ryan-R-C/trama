# Trama

Trama is an open-source base repository of agent skills, subagents, hooks and text templates that takes a conversation or a task description to an approved pull request. Nothing becomes code before three recorded human approvals: the spec, the plan and the pull request.

> **Status:** early development. The skills, the hooks and the `trama` CLI do not exist yet.

## Two ways to start

- **New product:** create a repository from this template, then run `/trama-init`.
- **Existing project without AI:** run `trama adopt <repository>`.

Each product gets two public repositories: the scaffold, which holds the process (specs, plans, decisions, approvals, board, reviews), and the app, which holds the code and lives in the scaffold's `app/` folder with its own git.

Always open your coding agent at the root of the scaffold: project hooks load from the folder where the session starts.

## Inspiration

Trama was inspired by Urdume and by Curso em Vídeo. No text, skill or file from Urdume is reused here.

## License

[MIT](LICENSE)
