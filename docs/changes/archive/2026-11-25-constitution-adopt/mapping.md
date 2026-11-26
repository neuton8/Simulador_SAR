# Constitution adopt: mapping

| Source file:line | Text | Destination |
| --- | --- | --- |
| AGENTS.md:1 | `# SAR Simulator` | AGENTS.md Conventions (title, kept) |
| AGENTS.md:3 | Shared rules for every coding agent ... Claude Code notes live in `CLAUDE.md`. | AGENTS.md Conventions (header line, kept) |
| AGENTS.md:5 | Read `docs/SPEC.md` before adding any feature; open questions are in `docs/DECISIONS.md`. | AGENTS.md Conventions (header line, reworded to the template) |
| AGENTS.md:8 | English only (UI, code, identifiers, comments, docs). | AGENTS.md C-01 |
| AGENTS.md:9 | Backend in `api/` ...; frontend in `web/` ... | AGENTS.md Conventions |
| AGENTS.md:10 | Atomic design: primitives (one pure function, one equation) -> stages -> pipelines. | AGENTS.md Conventions (layers) + C-11 (one pure function, one equation) |
| AGENTS.md:10 | Each primitive declares its LaTeX equation + symbol legend in metadata next to the function; | AGENTS.md C-11 |
| AGENTS.md:10 | the frontend shows it behind a "?" button (KaTeX). | AGENTS.md Conventions |
| AGENTS.md:11 | Imports go down the layers: the contracts ... define them. | AGENTS.md C-12 |
| AGENTS.md:11 | A new package in `api/src/sar_sim/` gets its place in the layer list. | AGENTS.md C-12 |
| AGENTS.md:11 | When a check flags an import, move the shared fact down a layer or pass it in as an argument. | AGENTS.md C-12 |
| AGENTS.md:12 | Stateless API cached by params hash; | AGENTS.md Conventions |
| AGENTS.md:12 | SI units; API returns colormapped PNGs + small JSON, not raw arrays; frontend API types are generated from OpenAPI. | AGENTS.md C-13 |
| AGENTS.md:13 | A hook that fetches an API result ... wraps `useApiResult` ...; no fetch effect disables `react-hooks/exhaustive-deps`. | AGENTS.md C-14 |
| AGENTS.md:14 | Dark theme only. Glass ... for chrome; opaque dark canvases for plots (Canvas + D3). | AGENTS.md C-15 |
| AGENTS.md:15 | pytest validates backend behavior and Vitest ... the pure modules of `web/src/lib/`; the user validates the app visually. | AGENTS.md Conventions |
| AGENTS.md:15 | A new or changed pure module in `web/src/lib/` ... comes with Vitest tests ...; shared fixtures live in `web/src/test/`. | AGENTS.md C-16 |
| AGENTS.md:15 | Quick loop while iterating: `cd api && uv run pytest -m "not slow"`; | AGENTS.md Commands |
| AGENTS.md:15 | a test taking 1 s or more (itself or through a fixture) gets `@pytest.mark.slow`; | AGENTS.md C-17 |
| AGENTS.md:15 | a plan's done-when runs the full `uv run pytest` and `uv run lint-imports`, and `pnpm test` when it touches `web/`. | AGENTS.md C-18 |
| AGENTS.md:16 | Project skills live in `.claude/skills/` (`.agents/skills` links to it). | AGENTS.md Conventions |
| AGENTS.md:16 | New primitives/stages: follow the `primitive-function` skill. | AGENTS.md C-11 |
| AGENTS.md:16 | Commits: follow the `conventional-commits` skill. | AGENTS.md C-09 |
| AGENTS.md:16 | Docstring/test audits: follow `.claude/agents/docstring-test-generator.md` ... | AGENTS.md Conventions |
| AGENTS.md:19 | Plan before acting and get the user's approval before editing, unless the request is a minor change (below). | AGENTS.md C-02 |
| AGENTS.md:20 | The strongest model writes plans, fully explicit ... (see `docs/PLANNING_TEMPLATE.md`). | AGENTS.md C-05, reworded: principia's plan format first, the template as fallback (user said yes) |
| AGENTS.md:20 | Each plan's `## Implementer` names the model and effort ... | AGENTS.md C-05 |
| AGENTS.md:21 | Grill first: every plan starts with Matt Pocock's `grilling` skill (`/grill-me` calls it). | AGENTS.md C-06, reworded: principia `/grill` first, Matt Pocock's skill and by hand as fallbacks; `/grill-me` alias dropped (user said yes) |
| AGENTS.md:21 | If no decision is open, say so in one line and move on. | AGENTS.md C-06 |
| AGENTS.md:21 | Where the skill is not installed, interview the same way: ... | AGENTS.md C-06 |
| AGENTS.md:21 | Record the answers in the plan's `## Decisions` section. | AGENTS.md C-06 |
| AGENTS.md:22-27 | Minor change: edit without a plan when all five hold: 1 ... 5 ... | AGENTS.md C-03 (trivial principle) |
| AGENTS.md:29 | Open with one line, `Minor change, no plan: ...`, then edit without waiting. | AGENTS.md C-04 |
| AGENTS.md:29 | Run the quick checks of each side touched (api: ...; web: ...; docs only: none), then post the done report (see Git). | AGENTS.md C-04 (commands moved to Commands) |
| AGENTS.md:29 | The moment a criterion fails, stop, name it, and plan instead. | AGENTS.md C-04 |
| AGENTS.md:29 | "plan it" forces a plan; "no plan" forces the minor path, though criteria 1-4 still stop it. | AGENTS.md C-04 |
| AGENTS.md:32 | Agents never run `git add`, `git commit` or `git push`, and stage nothing; the user runs them. | AGENTS.md C-07 (git principle) |
| AGENTS.md:33 | When a whole plan or minor change is done, post a done report and wait: ... | AGENTS.md C-09 |
| AGENTS.md:33 | The user checks the result first. Fixes they ask for go into the same commit and get a new report. | AGENTS.md C-09 |
| AGENTS.md:33 | Only after their go-ahead, post its commit as one fenced `bash` block ... | AGENTS.md C-09 |
| AGENTS.md:34 | Exactly one commit per plan or minor change ... | AGENTS.md C-08 |
| AGENTS.md:34 | A task too big for one commit is split into several plans, never into several commits; never one commit per edit. | AGENTS.md C-08 |
| AGENTS.md:35 | Never add an agent as co-author ... This overrides any harness default. | AGENTS.md C-10 |
| CLAUDE.md:1 | `@AGENTS.md` | CLAUDE.md (unchanged) |
| CLAUDE.md:3-4,11-12 | Claude Code notes (models, settings, audits) | CLAUDE.md (unchanged) |
| CLAUDE.md:5-8 | Implementer dispatch | CLAUDE.md, scoped to template plans; principia plans follow their orchestration (user said yes) |
| CLAUDE.md:10 | Plans through plan mode | CLAUDE.md, scoped to template plans (user said yes) |
| CLAUDE.md:9 | Grilling: invoke `mattpocock-skills:grilling` ... | CLAUDE.md, reworded: principia `/grill` first, this as the fallback |
| (new) | Theory first for computed quantities (papers: `papers/`, to download: `papers/TO_DOWNLOAD.md`) | AGENTS.md C-19 (added at the user's request) |
