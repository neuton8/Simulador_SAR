@AGENTS.md

# Claude Code notes
- Models: Opus or higher plans; Sonnet/Haiku (effort <= high) implements.
- Grilling: invoke `mattpocock-skills:grilling` (the plugin is enabled in `.claude/settings.json`; `grill-me` cannot be invoked by the model). In plan mode, ask each round with AskUserQuestion: at most 4 questions per call, the recommended option first and marked "(Recommended)".
- `.claude/settings.json` denies `git add`, `git commit` and `git push`.
- Docstring/test audits: run the `docstring-test-generator` subagent (`.claude/agents/`).
