@AGENTS.md

# Claude Code notes
- Models: Opus or higher plans; Sonnet/Haiku (effort <= high) implements.
- Grilling: invoke `mattpocock-skills:grilling` (the plugin is enabled in `.claude/settings.json`; `grill-me` cannot be invoked by the model). Ask each round with AskUserQuestion: at most 4 questions per call, the recommended option first and marked "(Recommended)".
- Plans: present every plan through plan mode: `EnterPlanMode`, write it (in the `docs/PLANNING_TEMPLATE.md` format, plus a Context section) to the plan file the harness names, then `ExitPlanMode`. The VS Code extension opens it in the review view, where the user selects passages and comments. Apply the comments and call `ExitPlanMode` again until the user approves.
- `.claude/settings.json` denies `git add`, `git commit` and `git push`.
- Docstring/test audits: run the `docstring-test-generator` subagent (`.claude/agents/`).
