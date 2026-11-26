# Brief for the area writers (specify adopt)

Repo root: `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR` (call it `<root>`).
We are converting the old prose spec `<root>/docs/SPEC.md` (327 long lines) into area files of EARS requirements, without losing a sentence and without changing what the system does. Work read-only on everything except the files your task names.

## Read first

1. `/home/severo/Documentos/github_neuton/principia/skills/specify/SPEC-FORMAT.md` (area template, EARS rules, citation form).
2. `/home/severo/Documentos/github_neuton/principia/skills/grill/THEORY-FORMAT.md` (theory doc template) — only if your task writes theory docs.
3. The two finished examples, for style and granularity: `<root>/docs/changes/specify-adopt/proposal/docs/spec/app.md` and `.../api.md`, and their rows in `<root>/docs/changes/specify-adopt/mapping.md`.
4. The index `<root>/docs/changes/specify-adopt/proposal/docs/SPEC.md` (glossary, areas table and prefixes).
5. Your source lines of `<root>/docs/SPEC.md` (use the Read tool with offset/limit; line numbers matter).

## Area file rules

- Path: `<root>/docs/changes/specify-adopt/proposal/docs/spec/<file>.md`, file names as in the index's Areas table.
- Template: `# <Area name> (R-<PFX>)`, 1–2 intro sentences, `## Requirements` with `###` groups, `## Assumptions`, last line `Retired: none`.
- Every requirement: one line, starts exactly `- **R-<PFX>-NN** `, exactly one SHALL, EARS pattern (THE SYSTEM SHALL / WHEN / WHILE / IF ... THEN / WHERE), testable, units on every quantity. Number from 01 consecutively in file order.
- State behaviour only. Reasons ("because", "so that"), history ("Plan B2", "T3 is implemented", "was moved from", dates) and measured numbers are not requirements.
- A computed value cites its equation as `docs/theory/<topic>.md eq. (n)` (no backticks around the citation, one citation per equation, never "eq. (1) and (2)").
- Defaults and limits that the code enforces ARE requirements (e.g. "at most 16 targets", "default 1", "rejected with 422").
- Behaviour you see in the code but the old spec never states: add the R-line only if it is clearly user-visible, and give its mapping row the source `code: <path>:<line>` and destination `R-PFX-NN (code-only, kept only with the user's yes)`. Keep these few (at most ~5 per area).
- Check facts against the code when a sentence looks stale (a removed feature, a renamed id). If the old text is false today, do not write an R-line: map it `dropped (user said yes): <why it is false>` and say so in your report.

## Mapping rows

Write your rows to `<root>/docs/changes/specify-adopt/mapping-<PFX>.md` (one file per area; NOT the shared mapping.md), starting with `## Area <PFX> (\`docs/spec/<file>.md\`)` then the table `| Source file:line | Text | Destination |`.
- Every sentence of your source lines gets a row (long sentences may be quoted with `...`). Nothing is lost.
- Destination is one of: `R-PFX-NN` (several allowed), `Assumption (PFX)`, `Constraints`, `Glossary`, `D-entry candidate` (reasons, history, rejected alternatives), `theory candidate: docs/theory/<topic>.md` (equations), `test-case candidate: docs/theory/<topic>.md` (worked or measured values), `README.md`, `AGENTS.md Conventions`, `R-<OTHER PFX> (area <OTHER>)` (belongs to another area), or `dropped (user said yes): <reason>` (drifting counts, internal function/hook names with no behaviour, false statements).
- A sentence that belongs to another area: map it to that area's prefix and do not write the requirement yourself — unless your task says you own that area too.

## Theory docs (only if your task lists topics)

- Path `<root>/docs/changes/specify-adopt/proposal/docs/theory/<topic>.md`, THEORY-FORMAT template, `Status: Draft`.
- Move each equation of the old spec verbatim into LaTeX display math with `\tag{n}`, numbered from 1 per doc, each followed (blank line, paragraph, blank line) by an `**In words**:` paragraph of 2–4 sentences that uses only numbers that appear in that equation's Source or in the old spec's worked values for it.
- Source line under each equation: the citation the old spec gives (e.g. "Source: Handout eq. (5.8)." or "Source: Cumming & Wong (2005), eq. (6.25)."), or "Source: to be found." when it gives none. For a "by analogy" equation write "Source: to be found (by analogy with handout eq. (5.26), per the old spec)." Do not invent page numbers or DOIs.
- Notation table: one row per symbol, unit, and the name in the code (look it up in `<root>/api/src/sar_sim/`; grep the primitive). Put modelling assumptions the old spec states (stop-and-go, flat Earth, small angle, ...) under Assumptions, and the old spec's worked/measured values under a `## Test-case candidates` section at the end (a table: quantity, value, conditions, old spec line).
- References: list the handout as "[H] Course handout (SAR lecture notes), chapter 5 and 7. Listed in `papers/TO_DOWNLOAD.md`." and Cumming & Wong as "[CW] Cumming, I. G. and Wong, F. H. (2005), Digital Processing of Synthetic Aperture Radar Data, Artech House. Listed in `papers/TO_DOWNLOAD.md`." Only list the ones the doc cites. Do not edit `papers/TO_DOWNLOAD.md` yourself; list in your report which references your docs use.
- No R-IDs inside theory docs.

## Report

End with a short report: files written, R-line count per area, theory docs and equation count, every `dropped` row with its reason, every code-only R-line, and any old sentence you were unsure where to map.
Do not touch `<root>/docs/SPEC.md`, `<root>/docs/DECISIONS.md`, `mapping.md`, other areas' files, or any code. Do not run git add/commit/push.
