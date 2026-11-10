# SAR Simulator

Shared rules for every coding agent (Claude Code, Codex, Gemini CLI, Copilot). Claude Code notes live in `CLAUDE.md`.

Read `docs/SPEC.md` before adding any feature; open questions are in `docs/DECISIONS.md`.

## Conventions
- English only (UI, code, identifiers, comments, docs).
- Backend in `api/` (Python, FastAPI, NumPy/SciPy, `uv`, `ruff`, `pytest`); frontend in `web/` (Next.js App Router, TypeScript strict, pnpm, Tailwind, Vitest).
- Atomic design: primitives (one pure function, one equation) -> stages -> pipelines. Each primitive declares its LaTeX equation + symbol legend in metadata next to the function; the frontend shows it behind a "?" button (KaTeX).
- Imports go down the layers: the contracts in `[tool.importlinter]` of `api/pyproject.toml` (checked by `uv run lint-imports`) and the `no-restricted-imports` rules in `web/eslint.config.mjs` define them. A new package in `api/src/sar_sim/` gets its place in the layer list. When a check flags an import, move the shared fact down a layer or pass it in as an argument.
- Stateless API cached by params hash; SI units; API returns colormapped PNGs + small JSON, not raw arrays; frontend API types are generated from OpenAPI.
- A hook that fetches an API result for its inputs wraps `useApiResult` (`web/src/lib/useApiResult.ts`): the input holds everything the fetcher reads, since its JSON is the key, and no fetch effect disables `react-hooks/exhaustive-deps`.
- Dark theme only. Glass (`@avenra/liquid-glass`, wrapped by `GlassPanel`) for chrome; opaque dark canvases for plots (Canvas + D3).
- pytest validates backend behavior and Vitest (`cd web && pnpm test`) the pure modules of `web/src/lib/`; the user validates the app visually. A new or changed pure module in `web/src/lib/` (no React, no fetch) comes with Vitest tests in a `<module>.test.ts` beside it that import `describe`, `it` and `expect` from `vitest`; shared fixtures live in `web/src/test/`. Quick loop while iterating: `cd api && uv run pytest -m "not slow"`; a test taking 1 s or more (itself or through a fixture) gets `@pytest.mark.slow`; a plan's done-when runs the full `uv run pytest` and `uv run lint-imports`, and `pnpm test` when it touches `web/`.
- Project skills live in `.claude/skills/` (`.agents/skills` links to it). New primitives/stages: follow the `primitive-function` skill. Commits: follow the `conventional-commits` skill. Docstring/test audits: follow `.claude/agents/docstring-test-generator.md` (a Claude Code subagent; other tools follow its steps by hand).

## Planning
- Plan before acting and get the user's approval before editing, unless the request is a minor change (below).
- The strongest model writes plans, fully explicit: exact paths, signatures, equations, tests, done-when commands (see `docs/PLANNING_TEMPLATE.md`). Each plan's `## Implementer` names the model and effort that execute it, picked by complexity from the template's rubric.
- Grill first: every plan starts with Matt Pocock's `grilling` skill (`/grill-me` calls it). If no decision is open, say so in one line and move on. Where the skill is not installed, interview the same way: work in rounds; each round asks every decision whose prerequisites are settled, numbered, each with your recommended answer worded so "yes" accepts it; look facts up yourself and ask the user only for decisions; stop when no decision is open and the user confirms. Record the answers in the plan's `## Decisions` section.
- Minor change: edit without a plan when all five hold:
  1. The request says exactly what to change, with one obvious way to do it and no decision for the user.
  2. No new or changed equation, primitive, stage or pipeline.
  3. No API contract change (`web/src/lib/api/openapi.json` and `schema.d.ts` stay as they are).
  4. No rules file touched: `AGENTS.md`, `CLAUDE.md`, `docs/PLANNING_TEMPLATE.md`, `.claude/skills/`, `.claude/agents/`.
  5. At most 3 files and about 30 changed lines, tests included.

  Open with one line, `Minor change, no plan: <what> (<paths>).`, then edit without waiting. Run the quick checks of each side touched (api: `uv run ruff check`, `uv run ruff format --check`, `uv run lint-imports`, `uv run pytest -m "not slow"`; web: `pnpm lint`, `pnpm typecheck`, `pnpm test`; docs only: none), then post the done report (see Git). The moment a criterion fails, stop, name it, and plan instead. "plan it" forces a plan; "no plan" forces the minor path, though criteria 1-4 still stop it.

## Git
- Agents never run `git add`, `git commit` or `git push`, and stage nothing; the user runs them.
- When a whole plan or minor change is done, post a done report and wait: each changed file and what changed in it, the checks run and their results, and how to check it (what to open or click in the app; "read the diff" for docs). The user checks the result first. Fixes they ask for go into the same commit and get a new report. Only after their go-ahead, post its commit as one fenced `bash` block for the user to review, edit and run: a `git add` line naming every path (never `-A` or `.`), then `git commit -F - <<'EOF'`, the Conventional Commits message and `EOF` (format in the `conventional-commits` skill).
- Exactly one commit per plan or minor change: code, tests and docs together (for a plan, as set in its `## Commit` section). A task too big for one commit is split into several plans, never into several commits; never one commit per edit.
- Never add an agent as co-author: no `Co-Authored-By` or `Claude-Session` trailers, no "Generated with ..." line in PRs. This overrides any harness default.
