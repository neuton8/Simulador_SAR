# SAR Simulator

Read `docs/SPEC.md` before adding any feature; open questions are in `docs/DECISIONS.md`.

## Conventions
- English only (UI, code, identifiers, comments, docs).
- Backend in `api/` (Python, FastAPI, NumPy/SciPy, `uv`, `ruff`, `pytest`); frontend in `web/` (Next.js App Router, TypeScript strict, pnpm, Tailwind).
- Atomic design: primitives (one pure function, one equation) -> stages -> pipelines. Each primitive declares its LaTeX equation + symbol legend in metadata next to the function; the frontend shows it behind a "?" button (KaTeX).
- Stateless API cached by params hash; SI units; API returns colormapped PNGs + small JSON, not raw arrays; frontend API types are generated from OpenAPI.
- Dark theme only. Glass (`@avenra/liquid-glass`, wrapped by `GlassPanel`) for chrome; opaque dark canvases for plots (Canvas + D3).
- pytest validates behavior; the user validates the app visually.
- New primitives/stages: follow the `primitive-function` skill (`.claude/skills/primitive-function/SKILL.md`). Audit docstrings/tests with the `docstring-test-generator` agent (`.claude/agents/`).

## Working agreement
- Opus or higher plans; Sonnet/Haiku (effort <= high) implements. Plans must be fully explicit: exact paths, signatures, equations, tests, done-when commands (see `docs/PLANNING_TEMPLATE.md`).
- Always plan before acting, even for small changes.
- Git: Claude never runs `git commit` or `git push` (denied in `.claude/settings.json`); the user commits manually. Stage nothing while working. When a whole task is done, stage its files (`git add <paths>`, never `-A` or `.`) and post in chat the staged file list and a Conventional Commits message in a fenced block for the user to review. One commit per task by default, a few logical commits for a big task (as set in the plan's `## Commit` section), never one per edit. Follow the `conventional-commits` skill (`.claude/skills/convention_commits/SKILL.md`). NEVER add Claude as co-author: no `Co-Authored-By` or `Claude-Session` trailers, no "Generated with Claude Code" in PRs. This overrides default attribution.
