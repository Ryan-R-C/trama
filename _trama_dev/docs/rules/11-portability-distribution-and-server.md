## 11. Portability, distribution and server

**RN-901 — Skill folders.** [Q 2.8] Skills MUST exist once, in `skills/` at the root of the base repository, which is the plugin's skills folder (RN-909). Claude Code reads them through the plugin. For Codex and Copilot, `trama sync` MUST generate `.agents/skills/` from that source. (Changed on 2026-12-18: before, the source was `.agents/skills/`, with links in `.claude/skills/`.)

**RN-902 — Sync.** `trama sync` MUST generate `.agents/skills/` from the plugin's `skills/`, by link or, where links do not work, by copy. CI MUST reject a copy that differs from the source. (Changed on 2026-12-18: before, the sync recreated the links in `.claude/skills/`.)

**RN-903 — Frontmatter.** Skills MAY use fields that only Claude Code has. If a tool rejects those fields, `trama sync` MUST generate, for that tool's folder, copies with only the six fields of the Agent Skills standard.

**RN-904 — New product.** [Q 2.6] `trama-init` MUST ask for the name, create the app's public repository on GitHub, clone it into `app/`, delete `_trama_dev/` and reset `.trama/board.json` and `.trama/approvals/`. It MUST NOT generate app code (RN-103).

**RN-905 — Updates.** [Q 2.9] Skills, subagents and hooks MUST be updated through the plugin (RN-909), not copied into the scaffold. `trama update --version <tag>` MUST download only the templates and the configuration of that tag of the base repository, show the diff and apply only what you confirm. A locally edited file MUST NOT be overwritten without confirmation.

**RN-906 — GitHub Actions.** [Q 8.4, 8.5, 8.6] A scaffold issue with the `trama:plan` label MUST trigger the specification and the plan in a draft PR. The workflow MUST limit the run to `MAX_TURNS_PLAN` turns, and each implementation task to `MAX_TURNS_IMPLEMENT` turns and `JOB_TIMEOUT_MIN` minutes.

**RN-907 — Self-hosted runner.** [Q 8.7] The runner MUST use the Agent SDK with `setting_sources` including `"project"`, the `dontAsk` mode and a closed list of tools; MUST check that the skill exists in the `slash_commands` list of the initial message before dispatching `/skill`; MUST stop at each gate; and MUST run each job in a container without root, with network access only to the API, GitHub and the package registry.

**RN-908 — Secrets on the server.** The execution environment on the server MUST receive only the API key and a short-lived GitHub App token, limited to contents, issues and pull requests of the product's two repositories.

**RN-909 — Claude Code plugin.** [Owner's decision, 2026-12-18] The base repository MUST also be a Claude Code plugin and marketplace: `.claude-plugin/plugin.json` with `name: "trama-agent"` and the same version as the package in `tools/trama/`, and `.claude-plugin/marketplace.json`, named `trama`, publishing the plugin at `"./"`. Skills live in `skills/<name>/`, subagents in `agents/` and hooks in `hooks/hooks.json`. The skill folders use the final English name without the `trama-` prefix, because Claude Code already shows `trama-agent:<name>`. The `trama-agente` skill joins the plugin as `skills/agent/` (owner's decision, 2026-12-18). A developer MUST be able to install everything with `/plugin marketplace add` and `/plugin install`, and a scaffold MUST declare the plugin in `extraKnownMarketplaces` and `enabledPlugins` in `.claude/settings.json`. The version MUST go up with every change to the plugin, because Claude Code caches the plugin by version and only updates an installed plugin when the version changes. With `"source": "./"`, the marketplace follows the ref it was added from; to pin a tag, the entry MUST use a git source with `ref`, or the pin lives in a separate marketplace.

**RN-910 — Entry skill.** [Owner's decision, 2026-12-18] The plugin MUST have the `using-trama` skill, which does no work: it reads the state from the files (briefing, spec, plan, approvals, board) and calls the skill for the next stage, through a routing table written in the skill itself. It MUST NOT call `approve`, `publish` or `guided-test`; at those gates it MUST tell the human the exact command to type, which at the approval gate is the terminal command of RN-503 (RN-509, RN-609). While the `publish` skill does not exist, after an approved review `using-trama` MUST say that the task is ready to publish, and open the PR only when the human asks. Only `using-trama` and `orchestrate` MAY call another skill. If the developer asks not to use Trama for a task, the skill obeys, and the hooks still apply.

**RN-911 — Session start.** A plugin `SessionStart` hook, with matcher `startup|clear|compact`, MUST find the project folder: the session's folder or the nearest ancestor that has `.trama/`. Then:

- at the root of a Trama project, it MUST inject the text of `using-trama`;
- in a subfolder of a Trama project, such as `app/`, it MUST inject a line asking to open the session at the root;
- in the base repository, recognized by `_trama_dev/`, it MUST NOT route through `using-trama`, because the product spec is not at the template's root (RN-206); it MUST inject a line that says to follow `_trama_dev/CLAUDE.md`;
- outside any Trama project, it MUST inject a single line that says how to start one, with `/trama-agent:init` or `/trama-agent:adopt` once those skills exist;
- if it cannot read `using-trama`, it MUST say so and say to load it through the Skill tool, without claiming that the folder is not a Trama project.

The hook MUST use only the standard library (RN-701) and run with `python3`, falling back to `python` and then `py -3` when it is missing, so that it works in Git Bash on Windows. The plugin's guards MUST use the same project folder: they exit with 0 without acting only outside any Trama project, and inside one they still fail closed (RN-706).

**RN-912 — Installed CLI.** Outside the base repository, skills MUST call the CLI as `trama …`, installed with `uv tool install` from the base repository's tag. The `SessionStart` hook MUST check whether `trama --version` equals the plugin's version and, if it does not, give the command that fixes it.
