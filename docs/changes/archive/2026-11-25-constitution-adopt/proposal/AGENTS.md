# SAR Simulator
Shared rules for every coding agent (Claude Code, Codex, Gemini CLI, Copilot). Claude Code notes: `CLAUDE.md`.
What the system does: `docs/SPEC.md` (read it before adding any feature). Why, and the open questions: `docs/DECISIONS.md`.

## Constitution (v1.0, amended 2026-11-25)
- **C-01 MUST** English only for code, identifiers, comments, docs and UI text.
- **C-02 MUST** Plan before acting and get the user's approval before editing, unless the change is minor (C-03).
- **C-03 MUST** A change is trivial (minor) only when all five hold: (1) the request says exactly what to change, with one obvious way to do it and no decision for the user; (2) no new or changed equation, primitive, stage or pipeline; (3) no API contract change (`web/src/lib/api/openapi.json` and `schema.d.ts` stay as they are); (4) no rules file touched (`AGENTS.md`, `CLAUDE.md`, `docs/PLANNING_TEMPLATE.md`, `.claude/skills/`, `.claude/agents/`); (5) at most 3 files and about 30 changed lines, tests included.
- **C-04 MUST** A minor change opens with one line, `Minor change, no plan: <what> (<paths>).`, is edited without waiting, runs the quick checks of each side touched (Commands) and ends with the done report (C-09); the moment a C-03 criterion fails, stop, name it and plan instead. "plan it" forces a plan; "no plan" forces the minor path, though criteria 1-4 still stop it.
- **C-05 MUST** The strongest model writes plans, fully explicit: exact paths, signatures, equations, tests, done-when commands; in principia's plan format when `/grill` writes it, else in `docs/PLANNING_TEMPLATE.md`, whose `## Implementer` names the model and effort that execute it, picked by the template's rubric.
- **C-06 MUST** Every plan starts with grilling: principia's `/grill` where installed, else Matt Pocock's `grilling` skill, else by hand (rounds of every decision whose prerequisites are settled, numbered, each with a recommended answer that "yes" accepts; facts looked up, only decisions asked; stop when none is open and the user confirms); if none is open, say so in one line. The answers go in the plan's `## Decisions`.
- **C-07 MUST** Agents never run `git add`, `git commit` or `git push`, and stage nothing; the user runs them.
- **C-08 MUST** Exactly one commit per plan or minor change: code, tests and docs together (for a plan, as its `## Commit` section sets); a task too big for one commit is split into several plans, never into several commits.
- **C-09 MUST** When a plan or minor change is done, post a done report (each changed file and what changed, the checks run and their results, how to check it in the app, or "read the diff" for docs) and wait for the user's check; requested fixes join the same commit with a new report; only after the go-ahead, post one fenced `bash` block: a `git add` line naming every path (never `-A` or `.`), then `git commit -F - <<'EOF'`, the Conventional Commits message (the `conventional-commits` skill) and `EOF`.
- **C-10 MUST** Never add an agent as co-author: no `Co-Authored-By` or `Claude-Session` trailers, no "Generated with ..." line in PRs; this overrides any harness default.
  - Check: `! git log -50 --format=%B | grep -qiE '^(co-authored-by|claude-session):'`
- **C-11 MUST** Each primitive is one pure function for one equation and declares its LaTeX equation and symbol legend in metadata next to the function; new primitives and stages follow the `primitive-function` skill.
- **C-12 MUST** Imports go down the layers set by `[tool.importlinter]` in `api/pyproject.toml` and the `no-restricted-imports` rules in `web/eslint.config.mjs`; a new package in `api/src/sar_sim/` gets its place in the layer list; a flagged import is fixed by moving the shared fact down a layer or passing it in as an argument.
- **C-13 MUST** SI units inside the code; the API returns colormapped PNGs and small JSON, never raw arrays; frontend API types are generated from OpenAPI.
- **C-14 MUST** A hook that fetches an API result for its inputs wraps `useApiResult` (`web/src/lib/useApiResult.ts`); its input holds everything the fetcher reads, since its JSON is the key; no fetch effect disables `react-hooks/exhaustive-deps`.
- **C-15 MUST** Dark theme only: glass (`@avenra/liquid-glass`, wrapped by `GlassPanel`) for chrome, opaque dark canvases (Canvas + D3) for plots.
- **C-16 MUST** A new or changed pure module in `web/src/lib/` (no React, no fetch) comes with Vitest tests in a `<module>.test.ts` beside it that import `describe`, `it` and `expect` from `vitest`; shared fixtures live in `web/src/test/`.
- **C-17 MUST** A pytest test taking 1 s or more (itself or through a fixture) gets `@pytest.mark.slow`.
- **C-18 MUST** A plan's done-when runs the full `uv run pytest` and `uv run lint-imports`, and `pnpm test` when it touches `web/`.
- **C-19 MUST** Theory first for computed quantities (papers: `papers/`, to download: `papers/TO_DOWNLOAD.md`); the PDFs stay out of git (`papers/*.pdf` is ignored).
  - Check: `! git ls-files 'papers/*.pdf' | grep -q .`

## Commands
- Test (api, from `api/`): `uv run pytest`; quick loop: `uv run pytest -m "not slow"`
- Lint (api, from `api/`): `uv run ruff check && uv run ruff format --check && uv run lint-imports`
- Test and lint (web, from `web/`): `pnpm lint && pnpm typecheck && pnpm test`
- Build: `cd web && pnpm build` (CI); run locally with `./dev.sh`

## Conventions
- Backend in `api/` (Python, FastAPI, NumPy/SciPy, `uv`, `ruff`, `pytest`); frontend in `web/` (Next.js App Router, TypeScript strict, pnpm, Tailwind, Vitest).
- Atomic design: primitives -> stages -> pipelines; the frontend shows each primitive's equation behind a "?" button (KaTeX).
- Stateless API cached by params hash.
- pytest validates backend behavior, Vitest the pure modules of `web/src/lib/`; the user validates the app visually.
- Project skills live in `.claude/skills/` (`.agents/skills` links to it). Docstring/test audits follow `.claude/agents/docstring-test-generator.md` (a Claude Code subagent; other tools follow its steps by hand).
