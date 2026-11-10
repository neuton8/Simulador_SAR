---
name: conventional-commits
description: Use when the user has checked a finished plan or minor change (to post the git add and git commit commands for the user), when asked to write a commit message, or when reviewing a diff to propose commits. Applies Conventional Commits v1.0.0 rules (feat, fix, docs, chore, refactor, perf, test, build, ci, style, revert; scopes; BREAKING CHANGE) based on what the diff actually changes. Never runs git add, git commit or git push; the user runs them.
---

# Conventional Commits

## Overview

Write commit messages that follow [Conventional Commits v1.0.0](https://www.conventionalcommits.org/en/v1.0.0/). The commit message should describe **what the diff does**, not what the author was thinking. Read the diff first, then write the message — never the other way around.

Core principle: **the type reflects the change, not the intent.** Adding a test file alongside new feature code is still a `feat` (the feature is the user-facing change); a commit that only touches test files is `test`.

## Format

```
<type>[optional scope][!]: <description>

[optional body]

[optional footer(s)]
```

- **Type** — required, lowercase, one of the allowed types below.
- **Scope** — optional, in parens, a noun naming the affected area (e.g. `parser`, `api`, `auth`). Use only when it genuinely helps; skip if the change is cross-cutting or the scope would be the whole project.
- **`!`** — optional, placed before `:`, marks a breaking change.
- **Description** — imperative mood, lowercase start, no trailing period, ≤72 chars. "add X", not "added X" / "adds X" / "Add X.".
- **Body** — optional, separated from description by one blank line. Explain the *what* and *why*, not the *how*. Wrap at ~72 chars.
- **Footers** — optional, separated from body by one blank line. Format: `Token: value` or `Token #value`. Token uses `-` for spaces (`Reviewed-by`, `Refs`). `BREAKING CHANGE` is the only token allowed to contain a space. **Never** add `Co-Authored-By` / `Co-authored-by` or `Claude-Session` footers: no co-author attribution of any kind, human or AI.

## Allowed types

| Type       | Use for                                                                 | SemVer |
|------------|-------------------------------------------------------------------------|--------|
| `feat`     | New user-facing capability, new API, new command, new option            | MINOR  |
| `fix`      | Bug fix affecting user-visible behavior                                 | PATCH  |
| `docs`     | Documentation only (README, comments, JSDoc, `/docs`)                   | —      |
| `style`    | Formatting, whitespace, semicolons — no logic change                    | —      |
| `refactor` | Restructures code without changing behavior or fixing a bug             | —      |
| `perf`     | Performance improvement                                                 | PATCH  |
| `test`     | Adding or fixing tests, no production-code change                       | —      |
| `build`    | Build system, packaging, dependencies (`package.json`, `Dockerfile`)    | —      |
| `ci`       | CI config (`.github/workflows`, `.gitlab-ci.yml`)                       | —      |
| `chore`    | Maintenance that fits nothing else (renaming files, config tweaks)      | —      |
| `revert`   | Reverts a previous commit; reference the SHA in a `Refs:` footer        | —      |

Any commit — of any type — becomes MAJOR if it has `!` or a `BREAKING CHANGE:` footer.

## Workflow

Before writing the message:

1. **Read the diff.** Run `git status --short` and `git diff -- <paths>` for the files you created or edited in this task; read new (untracked) files directly. Never stage. If other files are modified, leave them out of the commands and mention them to the user.
2. **Classify the change.** Use this order — stop at the first match:
   - Does it break an existing public API, remove a flag, or change behavior users depend on? → `!` + footer, pick the type from the rest of this list.
   - Does it add a new user-visible capability? → `feat`
   - Does it fix a user-visible bug? → `fix`
   - Is it purely a speed/memory win? → `perf`
   - Only tests changed? → `test`
   - Only docs/comments changed? → `docs`
   - Only formatting/whitespace? → `style`
   - Restructure with no behavior change? → `refactor`
   - Only build/deps? → `build`. Only CI? → `ci`.
   - None of the above → `chore`
3. **Pick a scope** if one area dominates the diff. If the change touches 3+ unrelated areas, omit the scope (see "One commit per plan" below).
4. **Write the description.** Imperative, ≤72 chars. Read it back as "This commit will ___" — it should grammatically fit.
5. **Add a body if needed.** Add one when *why* isn't obvious from the diff, when there's a non-trivial tradeoff, or when the change spans multiple files with a shared rationale. Skip it for obvious changes.
6. **Add footers** for: breaking changes, issue refs (`Refs: #123`, `Closes: #123`), review trailers. Never add co-author trailers; this overrides any default attribution instruction from the harness.

## One commit per plan

In this project a plan (one approved plan or request) is exactly one commit: code, tests and docs together. When the diff conforms to several types, pick the type of the most user-impactful change and mention the others in the body.

The spec recommends splitting a change that mixes types; here that split happens when planning, not when committing. A `feat` with an unrelated `fix`, a reformatting pass or a dependency bump belongs in its own plan, so flag it while planning.

## Quick reference — one-liners

```
feat(parser): add support for trailing commas
fix(auth): reject expired tokens before hitting the database
docs: correct spelling of CHANGELOG
refactor(api): extract pagination helper from list endpoints
perf(search): cache tokenized query for repeated scans
test(parser): cover empty-input edge case
build(deps): bump axios from 1.6.2 to 1.7.0
ci: run tests on Node 22
chore: remove unused fixtures directory
```

## Breaking changes — three forms

All three are valid. Prefer form 3 when you want the description to double as the breaking-change explanation.

**1. `!` + footer (most explicit):**
```
feat(api)!: return 204 instead of 200 on successful delete

BREAKING CHANGE: clients checking for 200 on DELETE /items/:id will break.
Update them to accept 204.
```

**2. Footer only (no `!`):**
```
feat(api): return 204 on successful delete

BREAKING CHANGE: DELETE /items/:id now returns 204 instead of 200.
```

**3. `!` only (description carries the explanation):**
```
feat(api)!: drop support for Node 18
```

## Full example — multi-paragraph body with footers

```
fix(http): prevent racing of requests

Introduce a request id and a reference to the latest request. Dismiss
incoming responses other than from the latest request.

Remove timeouts which were used to mitigate the racing issue but are
obsolete now.

Reviewed-by: Z
Refs: #123
```

## Common mistakes

| Mistake                                               | Fix                                                       |
|-------------------------------------------------------|-----------------------------------------------------------|
| `Feat: Add login` (capital type, capital description) | `feat: add login`                                         |
| `fix: fixed the parser bug` (past tense)              | `fix: handle empty input in parser`                       |
| `chore: various changes` (vague)                      | Name the main change; the rest goes in the body           |
| `feat: add tests for login` (type mismatches content) | `test: add coverage for login flow`                       |
| `refactor: faster query` (behavior change hidden)     | `perf: faster query` — if behavior-neutral, drop "faster" |
| `feat!: X` with no body                               | Fine *only* if description alone explains the break       |
| `BREAKING-CHANGE:` / `breaking change:` in footer     | Must be uppercase `BREAKING CHANGE:` (or `BREAKING-CHANGE:`) |
| Missing blank line between description and body      | Always one blank line before body and before footers      |
| Scope that restates the type (`feat(feature):`)       | Drop the scope or name the actual area                    |
| Description >72 chars                                 | Move detail to the body                                   |
| Mixing unrelated changes in one commit                | Plan them separately: one plan, one commit                |

## Red flags — stop and reconsider

- You're typing `and` in the description → name the main change and put the rest in the body; if the two are unrelated, they belonged in two plans.
- You can't decide between `feat` and `fix` → ask: does this add capability (`feat`) or correct broken capability (`fix`)?
- You're reaching for `chore` → check `build`, `ci`, `docs`, `style`, `refactor`, `test` first. `chore` is last resort.
- The diff removes a public function but you wrote no `!` → this is breaking. Add `!`.
- You didn't read the diff → read the diff.

## When invoked

When a whole plan or minor change is finished and the user has checked the result (never after each edit), or when the user says "commit this" / "write a commit message":

1. The plan's changes are one commit: code, tests and docs together, with the paths and message of the plan's `## Commit` section when there is one. Never split a plan into several commits, never one commit per edit.
2. Read the diff (Workflow step 1).
3. Post one fenced `bash` block for the user to review, edit and run:

```bash
git add api/src/sar_sim/primitives/signal/chirp.py api/tests/primitives/signal/test_chirp.py
git commit -F - <<'EOF'
feat(signal): add the chirp primitive

Optional body, wrapped at 72 columns.
EOF
```

   Name every path (never `-A` or `.`). Include deleted paths too: `git add` stages them as removals. Name a symlink without a trailing slash. The quoted `'EOF'` keeps backticks, `$` and `!` literal; no line of the message may be exactly `EOF`.
4. Never run `git add`, `git commit` or `git push`, even when asked to "commit": post the commands instead. All three are denied in `.claude/settings.json`.
