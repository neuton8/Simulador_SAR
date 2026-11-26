@AGENTS.md

# Claude Code notes
- Models: Opus or higher plans; the plan's `## Implementer` names Haiku or Sonnet and an effort (low, medium or high).
- Implementer: for a principia plan (`docs/changes/<slug>/plan.md`), follow its orchestration instead. For a `docs/PLANNING_TEMPLATE.md` plan, in the turn the user approves it, dispatch it with `Agent`: `subagent_type: "general-purpose"`, the `model` and `effort` from `## Implementer`, no `isolation`, and this prompt (fill in the plan file path):
  > Implement the plan in `<plan file path>` exactly, following `AGENTS.md`. Run every command in its `## Done when` and report each one's output. If the plan leaves a gap (a decision it does not settle), stop and report the question; the planner settles it. End with your report; the planner handles the user's check and the commit.

  Then read the report and `git diff --stat`. Answer a gap from the plan's `## Decisions` or ask the user; send failures, answers and the user's fixes back to the same subagent with `SendMessage`. Once Done-when passes, post the done report and wait for the user's check (`AGENTS.md`, Git).
- Grilling: run principia's `/grill` when the plugin is installed; it sets its own question channel. Otherwise invoke `mattpocock-skills:grilling` (the plugin is enabled in `.claude/settings.json`; `grill-me` cannot be invoked by the model). Ask each round with AskUserQuestion: at most 4 questions per call, the recommended option first and marked "(Recommended)".
- Plans: present every `docs/PLANNING_TEMPLATE.md` plan through plan mode: `EnterPlanMode`, write it (in the `docs/PLANNING_TEMPLATE.md` format, plus a Context section) to the plan file the harness names, then `ExitPlanMode`. The VS Code extension opens it in the review view, where the user selects passages and comments. Apply the comments and call `ExitPlanMode` again until the user approves.
- `.claude/settings.json` denies `git add`, `git commit` and `git push`.
- Docstring/test audits: run the `docstring-test-generator` subagent (`.claude/agents/`).
