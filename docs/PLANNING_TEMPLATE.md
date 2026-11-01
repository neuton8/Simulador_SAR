# Task plan template

Plans are written by the strongest model (Claude: Opus or higher) and executed by a smaller one (Claude: Sonnet/Haiku, effort <= high). Grill the user first (see `AGENTS.md`, Planning). Fill every section; leave no design decision open.

## Goal
One or two sentences.

## Decisions
The grilling questions and the user's answers, one line each; "None open" when nothing was open.

## Files to create / edit
Exact paths, one per line, with what changes in each.

## Signatures
Exact function/class signatures, types and docstrings to implement.

## Equation
LaTeX string and symbol legend that the primitive declares in its metadata.

## Reuse
Existing registry/decorator patterns or helpers to use, by path.

## Tests to write
pytest file path and the exact behaviors/assertions (inputs, expected outputs, tolerances).

## Done when
Commands to run (e.g. `cd api && uv run pytest tests/...`, `uv run ruff check`) and their expected result.

## Commit
The one commit this plan ends with: code, tests and docs together (a task too big for one commit becomes several plans, never several commits). Give its `git add <paths>` line and its Conventional Commits message. When the whole plan is done, the implementer posts it as one fenced `bash` block (`git add <paths>`, then `git commit -F - <<'EOF'` … `EOF`) following the `conventional-commits` skill. The user reviews, edits and runs them. Never run `git add`, `git commit` or `git push`.
