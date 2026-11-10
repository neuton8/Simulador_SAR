# Contributing

This guide is for people. Coding agents follow [AGENTS.md](AGENTS.md), which adds rules of its own.

## Before you start
- Read [docs/SPEC.md](docs/SPEC.md) (the specification) and [docs/DECISIONS.md](docs/DECISIONS.md) (decisions and open questions) before adding a feature.
- For anything bigger than a small fix, open an issue first so the design can be agreed.

## Setup
Install [uv](https://docs.astral.sh/uv/), Node 24 and pnpm 12 (see the [README](README.md#develop)), then:

```bash
./dev.sh
```

## Conventions
- English everywhere: UI text, code, identifiers, comments and docs.
- SI units in the API (Hz, s, m, m/s).
- Backend atomic design: a primitive is one pure function with one equation, declared in LaTeX with its symbol legend next to the function; stages compose primitives; pipelines chain stages. New primitives follow [the primitive-function skill](.claude/skills/primitive-function/SKILL.md).
- Imports go down the layers: `app/` → `components/` → `lib/` in the web app, and the backend layers listed in `[tool.importlinter]` of `api/pyproject.toml`. `uv run lint-imports` and `pnpm lint` check them; fix a flagged import by moving the shared code down a layer or passing it in as an argument.
- Every backend change comes with pytest tests in `api/tests/`, mirroring `api/src/sar_sim/`.
- Mark a test `@pytest.mark.slow` when it, or a fixture it uses, takes 1 s or more (`uv run pytest --durations=20` lists the slowest). `uv run pytest -m "not slow"` is the quick loop; run the full `uv run pytest` before a pull request.
- Every change to a pure module in `web/src/lib/` (no React, no fetch) comes with Vitest tests in a `<module>.test.ts` beside it. `pnpm test` runs them once; `pnpm vitest` reruns them on every save.
- Frontend API types are generated from the OpenAPI schema, never written by hand (see [Test](README.md#test) in the README).

## Checks
Run these before opening a pull request. CI runs the same ones:

```bash
(cd api && uv run pytest && uv run ruff check src tests && uv run ruff format --check src tests && uv run lint-imports)
(cd web && pnpm lint && pnpm typecheck && pnpm test && pnpm build)
```

## Commits and pull requests
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) (`feat:`, `fix:`, `docs:`, ...); see [the conventional-commits skill](.claude/skills/conventional-commits/SKILL.md).
- One commit per change, or a few logical ones; no "wip" commits.
- Branch from `master`, keep CI green, and describe what changed and why. Add a screenshot for UI changes.
