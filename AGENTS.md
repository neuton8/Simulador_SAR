# SAR Simulator

Shared rules for every coding agent (Claude Code, Codex, Gemini CLI, Copilot). Claude Code notes live in `CLAUDE.md`.

Read `docs/SPEC.md` before adding any feature; open questions are in `docs/DECISIONS.md`.

## Conventions
- English only (UI, code, identifiers, comments, docs).
- Backend in `api/` (Python, FastAPI, NumPy/SciPy, `uv`, `ruff`, `pytest`); frontend in `web/` (Next.js App Router, TypeScript strict, pnpm, Tailwind).
- Atomic design: primitives (one pure function, one equation) -> stages -> pipelines. Each primitive declares its LaTeX equation + symbol legend in metadata next to the function; the frontend shows it behind a "?" button (KaTeX).
- Stateless API cached by params hash; SI units; API returns colormapped PNGs + small JSON, not raw arrays; frontend API types are generated from OpenAPI.
- Dark theme only. Glass (`@avenra/liquid-glass`, wrapped by `GlassPanel`) for chrome; opaque dark canvases for plots (Canvas + D3).
- pytest validates behavior; the user validates the app visually. Quick loop while iterating: `cd api && uv run pytest -m "not slow"`; a test taking 1 s or more (itself or through a fixture) gets `@pytest.mark.slow`; a plan's done-when runs the full `uv run pytest`.
- Project skills live in `.claude/skills/` (`.agents/skills` links to it). New primitives/stages: follow the `primitive-function` skill. Commits: follow the `conventional-commits` skill. Docstring/test audits: follow `.claude/agents/docstring-test-generator.md` (a Claude Code subagent; other tools follow its steps by hand).

## Planning
- Always plan before acting, even for small changes, and get the user's approval before editing.
- The strongest model plans; a smaller one implements at effort <= high. Plans must be fully explicit: exact paths, signatures, equations, tests, done-when commands (see `docs/PLANNING_TEMPLATE.md`).
- Grill first: every plan starts with Matt Pocock's `grilling` skill (`/grill-me` calls it). If no decision is open, say so in one line and move on. Where the skill is not installed, interview the same way: work in rounds; each round asks every decision whose prerequisites are settled, numbered, each with your recommended answer worded so "yes" accepts it; look facts up yourself and ask the user only for decisions; stop when no decision is open and the user confirms. Record the answers in the plan's `## Decisions` section.

## Git
- Agents never run `git add`, `git commit` or `git push`, and stage nothing; the user runs them.
- When a whole plan is done, post its commit as one fenced `bash` block for the user to review, edit and run: a `git add` line naming every path (never `-A` or `.`), then `git commit -F - <<'EOF'`, the Conventional Commits message and `EOF` (format in the `conventional-commits` skill).
- Exactly one commit per plan (one approved plan or request): code, tests and docs together, as set in the plan's `## Commit` section. A task too big for one commit is split into several plans, never into several commits; never one commit per edit.
- Never add an agent as co-author: no `Co-Authored-By` or `Claude-Session` trailers, no "Generated with ..." line in PRs. This overrides any harness default.
