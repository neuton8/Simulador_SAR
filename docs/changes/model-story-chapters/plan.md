---
status: done
slug: model-story-chapters
created: 2026-11-20
lane: feature
mode: classic
extras: [web-research, tree-of-thought]
---

# Plan: Story chapters as a notebook on /model

## Context

The `/model` Story view was too crowded: one 176-node graph with every equation on it. A first redesign (`plan-graph.md`, superseded and never committed) drew each chapter as its own left-to-right ELK graph. Seen in the app, it was still confusing. Even a small graph makes the student decode boxes and arrows instead of reading the derivation.

This plan replaces the graph with a **notebook**. A chapter becomes a scrolling column of full-width cells, one equation per cell, in dataflow order. Each cell shows its full equation, its inputs, what feeds it and what it feeds.

The top bar (chapter dots), the right panel, the → walk, the chapter grouping (`chapterGraph`) and Explore all stay. elkjs and the Story canvas go.

The working tree holds the uncommitted graph version. This plan edits it into the notebook version, and everything ships as one commit.

## User stories

Fixture: `web/src/test/modelFixture.ts` (unchanged). `chapterGraph` (already implemented and tested) drops input nodes, so:
- c2's cells are `p.mf`, `p.window`, `p.filter`, with edges `p.window→p.mf w` and `p.mf→p.filter H`;
- c1's cells are `p.time`, `p.chirp`;
- c3's cells are `p.image`, `p.chirp`.

`chapterOf`: `p.time`, `p.chirp` → 0; `p.mf`, `p.window`, `p.filter` → 1; `p.image` → 2.

### S1: A chapter reads top to bottom in dataflow order

Given a chapter, then its cells are its non-input nodes in topological order of the chapter's edges, with ties broken by the declared order, so every cell comes after the cells that feed it.
Validation: automated `web/src/lib/model/storySteps.test.ts` + manual: open chapter 1 and check that no cell uses one further down.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| O1 | `topoOrder(chapterGraph(fixture, index, "c2"))` | `["p.window","p.mf","p.filter"]` (differs from the declared order) | analytic: window→mf→filter | exact |
| O2 | `topoOrder(chapterGraph(fixture, index, "c3"))` | `["p.image","p.chirp"]` (no edge between them: declared order) | analytic | exact |
| O3 | `topoOrder(chapterGraph(fixture, index, "c1"))` | `["p.time","p.chirp"]` | analytic | exact |

### S2: Each cell shows what it uses, what feeds it and what it feeds

Given a cell, then:
- `uses` lists the input chips of its incoming input edges;
- `fedBy` lists one link per in-chapter source cell and one per other chapter (that chapter being the source's first chapter), in edge order, with quantities deduplicated;
- `feeds` is built the same way from the outgoing edges.

Validation: automated `web/src/lib/model/notebook.test.ts`.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| N1 | `notebookCells(fixture, index, chapterGraph(…,"c2"))` ids and steps | `[["p.window",0],["p.mf",1],["p.filter",2]]` | analytic | exact |
| N2 | the `p.window` cell | `uses` = `[{id:"i.beta", tex:"\\beta"}]`; `fedBy` = `[{kind:"chapter", chapter:0, quantities:["t_n"]}]`; `feeds` = `[{kind:"cell", id:"p.mf", step:1, quantities:["w"]}]` | analytic | toMatchObject, exact lengths |
| N3 | the `p.mf` cell | `uses` = `[]`; `fedBy` = `[{kind:"chapter", chapter:0, quantities:["s(t)"]}, {kind:"cell", id:"p.window", step:0, quantities:["w"]}]`; `feeds` = `[{kind:"cell", id:"p.filter", step:2, quantities:["H"]}, {kind:"chapter", chapter:2, quantities:["H"]}]` | analytic | toMatchObject, exact lengths |
| N4 | the `p.filter` cell | `uses` = `[{id:"i.fs", tex:"f_s"}]`; `fedBy` = `[{kind:"cell", id:"p.mf", step:1, quantities:["H"]}]`; `feeds` = `[{kind:"chapter", chapter:2, quantities:["S_{rc}"]}]` | analytic | toMatchObject, exact lengths |
| N5 | the `p.chirp` cell of c3 | `uses` = `[{id:"i.tau", tex:"\\tau"}]`; `fedBy` = `[{kind:"chapter", chapter:0, quantities:["t_n"]}]`; `feeds` = `[{kind:"chapter", chapter:1, quantities:["s(t)"]}]` | analytic | toMatchObject, exact lengths |

### S3: → walks the cells, then on to the next chapter

Given a chapter, when the user presses → and ←, then:
- the page opens with no current cell;
- → makes cell 1 current, then each next cell;
- → after the last cell opens the next chapter with no current cell;
- ← mirrors this, and ← from a chapter's top opens the previous chapter at its last cell;
- the current cell is scrolled to the centre.

Validation: automated (the existing `nextStep` cases S4.2–S4.6 in `storySteps.test.ts`, unchanged) + manual: walk chapter 12 into chapter 13 and back.

### S4: Neighbours are visible while walking

Given a current cell, then:
- it has a sky-blue ring;
- the cells that feed it have a teal left bar, and the cells it feeds a violet left bar;
- clicking a cell link scrolls to that cell and makes it current;
- clicking a chapter link opens that chapter.

Validation: manual: in chapter 12, step to Replica matched filter and see Chirp and the windows marked teal and Range filtering violet; click a link.

### S5: Equations read at full size

Given any cell, then its equation renders as display KaTeX at 1.25 rem, never scaled down; a too-wide equation scrolls sideways inside its cell.
Validation: manual: chapter 22's equations read without zooming.

### S6: Chrome and Explore

Given the Story view, then:
- the top bar (chapter, ‹ ›, 22 dots, dropdown, Story | Explore, Key) and the right panel (Decide, Be aware, current-cell details) work as before;
- the "Comes from" row sits at the top of the page and the "Used later in" row at the bottom;
- Explore is unchanged.

Validation: manual, plus `git diff --stat` of `ModelCanvas.tsx`, `flow.ts`, `layout.ts`, `lighting.ts`, `ExplorePanel.tsx` against HEAD → empty.

## Decisions

| # | Decision | Choice | Why | Ref |
| --- | --- | --- | --- | --- |
| 1 | Story layout | Notebook of cells (branch D), replacing the per-chapter ELK graph (branch C) | Seen in the app, the graph made the student decode arrows instead of reading the derivation | `tree.md`, `plan-graph.md` |
| 2 | Cell order | Topological order of the chapter's edges, ties broken by declared order | Reads top to bottom with no backward jumps | user |
| 3 | Cell content | Step number, title, badges, full display equation, role, then uses / fed by / feeds | Everything needed to follow the derivation in one place | user |
| 4 | Neighbour marks | The current cell gets a sky ring, its sources a teal bar and its consumers a violet bar | Shows the local dataflow without drawing edges | user |
| 5 | Details | Right panel as now (symbols, Try equation, source, code); cells don't repeat them | Cells stay compact and uniform | user |
| 6 | Chapter links | "Comes from" row at the top (one link per producing chapter, as entry chips today), "Used later in" row at the bottom | Same grouping as `chapterGraph` | user |
| 7 | Removed | elkjs, `chapterLayout.ts`, `StoryCanvas`, `StoryNodes`, `StoryEdge`, `useChapterLayout`, `stepOrder(layout)`, `edgeLook` | No graph in Story | user |
| 8 | Commit | One commit, replacing the uncommitted graph version | One change, one commit | AGENTS.md |

## Out of scope

- Explore, which is unchanged.
- API or `/catalog` changes.
- Removing the old Story code in `ModelCanvas.tsx`, `lighting.ts` and `StoryPanel.tsx`; that is a later cleanup.
- A Try equation form inside cells (it stays in the right panel).
- Mobile and screens below 1280 px.

## Risks and open questions

- Long chapters (35 cells) mean long scrolls. Mitigation: the walk scrolls the current cell to the centre, and its neighbours are marked.
- A cell's fed-by sources may sit far above it. Mitigation: a click on the link scrolls there.

## Tolerances

None: no floating-point assertions.

## Conventions

- Repo root: `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR`. Web app in `web/`. English only, TypeScript strict, Tailwind, dark theme only. Glass chrome is `GlassPanel`; the page area is opaque `bg-[var(--color-canvas)]`.
- Imports: `src/lib/**` must not import `components` or `app`; `src/components/**` must not import `app`. Pure modules live in `web/src/lib/` with a Vitest `<module>.test.ts` beside them (`describe`, `it`, `expect` from `vitest`).
- Model types come from `@/lib/api/client`. `indexModel` lives in `@/lib/model/index` (`nodes`, `incoming`, `outgoing`, `chapterOf`). `chapterGraph(model, index, chapterId)` lives in `@/lib/model/chapterGraph` and returns:
  - `nodes`: the non-input nodes, in declared order;
  - `edges`: the in-chapter edges, in model order;
  - `inputs`: `Map<id, {id,title,tex}[]>`;
  - `entry`: one chip per producing chapter, `{id:"entry:<i>", chapter:i, chapters:[i], title, quantities}`;
  - `exit`: at most one `{id:"exit", kind:"later", chapters, quantities}`;
  - `chipEdges`.
- No synchronous `setState` in an effect body; never disable `react-hooks/exhaustive-deps`.
- Shell before pnpm: `export PATH="$HOME/.nvm/versions/node/v24.22.0/bin:$PATH" && cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web`. Commands: `pnpm lint`, `pnpm typecheck`, `pnpm test`; one file: `pnpm exec vitest run <path>`.
- Agents never run `git add`, `git commit`, `git push` or `git rm`.

## Tasks

### T1: Notebook tests and stubs (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: none
- **Files**:
  - `web/src/lib/model/storySteps.ts` (modify: add stub)
  - `web/src/lib/model/storySteps.test.ts` (modify)
  - `web/src/lib/model/notebook.ts` (create, stub)
  - `web/src/lib/model/notebook.test.ts` (create)
- **Instructions**:
  1. In `storySteps.ts`, add a stub: `/** The chapter's cells in topological order of graph.edges; among ready nodes, the one earliest in graph.nodes first; nodes left over by a cycle follow in declared order. */ export function topoOrder(graph: ChapterGraph): string[] { void graph; throw new Error("not implemented"); }`. Keep `stepOrder`, `edgeLook` and `nextStep` for now; T3 removes the first two.
  2. In `storySteps.test.ts`:
     - delete the S4.1 test and every S5 test;
     - keep S4.2–S4.6;
     - add O1, O2 and O3 from the User stories verbatim, with the IDs in the test names.
  3. Create `notebook.ts` with the types below. `notebookCells` is a stub whose body is `throw new Error("not implemented")`.
     ```ts
     export type CellLink =
       | { kind: "cell"; id: string; step: number; title: string; quantities: string[] }
       | { kind: "chapter"; chapter: number; title: string; quantities: string[] };
     export interface NotebookCell { id: string; step: number; node: ModelNodeOut; uses: InputChip[]; fedBy: CellLink[]; feeds: CellLink[] }
     /** Cells in topoOrder; uses from graph.inputs; fedBy/feeds group non-input edges per in-chapter cell or per first chapter (index.chapterOf), in edge order, quantities deduplicated. Chapter link title: `Ch ${i+1} · ${chapter title}`; cell link title: the node title. */
     export function notebookCells(model: ModelOut, index: ModelIndex, graph: ChapterGraph): NotebookCell[]
     ```
     `InputChip` and `ChapterGraph` come from `./chapterGraph`.
  4. Create `notebook.test.ts` with N1–N5 verbatim, using `modelFixture()` from `@/test/modelFixture`, `indexModel` and `chapterGraph`. Use `toMatchObject` per link and assert array lengths.
- **Acceptance criteria**:
  - [ ] O1–O3 and N1–N5 exist with their IDs in the test names.
  - [ ] Each fails with `not implemented`, and nothing else fails.
  - [ ] S4.2–S4.6 still pass.
- **Verify**: `pnpm exec vitest run src/lib/model/storySteps.test.ts src/lib/model/notebook.test.ts` → the 8 new tests fail with `not implemented`, S4.2–S4.6 pass; `pnpm typecheck` → exit 0.
- **Don't**:
  - Edit files not listed under Files.
  - Implement the stubs.
  - Touch the fixture.

### T2: Implement topoOrder and notebookCells

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T1
- **Files**:
  - `web/src/lib/model/storySteps.ts` (modify)
  - `web/src/lib/model/notebook.ts` (modify)
- **Instructions**:
  1. `topoOrder`: Kahn's algorithm over `graph.nodes` and `graph.edges`.
     - Repeatedly take the ready node (in-degree 0 among those remaining) with the smallest index in `graph.nodes`.
     - If nodes remain with none ready (a cycle), append them in declared order.
  2. `notebookCells`: `order = topoOrder(graph)`, `step` = position in `order`, `node = index.nodes.get(id)`, `uses = graph.inputs.get(id) ?? []`.
     - `fedBy`: walk `index.incoming.get(id)` in order, skipping edges whose source is an input node.
       - If the source is a chapter cell, the key is `cell:<source>`, giving `{kind:"cell", id, step, title}`.
       - Otherwise the key is `chapter:<chapterOf(source)>`, giving `{kind:"chapter", chapter, title}`.
       - A link appears once per key, in first-appearance order, with quantities appended and deduplicated.
     - `feeds`: the same rule over `index.outgoing.get(id)`, using the target.
- **Acceptance criteria**:
  - [ ] O1–O3, N1–N5 and S4.2–S4.6 pass.
- **Verify**: `pnpm exec vitest run src/lib/model` → all pass; `pnpm lint && pnpm typecheck` → exit 0.
- **Don't**:
  - Edit files not listed.
  - Edit, overwrite or regenerate the test files written by T1, with any tool.

### T3: Replace the Story canvas with the notebook

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T2
- **Files**:
  - `web/src/components/model/StoryCell.tsx` (create)
  - `web/src/components/model/StoryNotebook.tsx` (create)
  - `web/src/components/model/StoryView.tsx` (modify)
  - `web/src/lib/model/storySteps.ts` (modify: remove `stepOrder` and `edgeLook`, and the `ChapterLayout` import)
  - Delete with plain `rm`: `web/src/components/model/StoryCanvas.tsx`, `StoryNodes.tsx`, `StoryEdge.tsx`, `useChapterLayout.ts`, `web/src/lib/model/chapterLayout.ts`, `web/src/lib/model/chapterLayout.test.ts`
  - `web/package.json` and `web/pnpm-lock.yaml`, through `pnpm remove elkjs`
  - Read only: `EquationNode.tsx` (chip look), `Badges.tsx`, `web/src/components/equation/Tex.tsx` and `TexText.tsx`, `StoryBar.tsx`, `StoryAside.tsx`, `DetailsPanel.tsx`
- **Instructions**:
  1. **`StoryCell.tsx`.** Props: `{ cell: NotebookCell; equation: string; current: boolean; mark: "none" | "source" | "consumer"; branch: string | null; inactive: boolean; note: boolean; inputInactive(id: string): boolean; onSelect(): void; onCell(id: string): void; onChapter(i: number): void; onInput(id: string): void }`. It renders a `<section>` with `id={"cell-" + cell.id}`, `scroll-mt-24`, `rounded-xl border border-white/10 bg-[#101622] p-4`, `cursor-pointer`, and `onClick={onSelect}`.
     - Look:
       - `current` → `ring-2 ring-sky-400`;
       - `mark === "source"` → `border-l-4 border-l-teal-400`;
       - `mark === "consumer"` → `border-l-4 border-l-violet-400`;
       - `note` → `ring-2 ring-amber-400` (only when not current);
       - `inactive` → `border-dashed opacity-50`.
     - Row 1: a muted `{step+1}`, the title (semibold), and on the right `BranchBadge`/`NoteBadge`/`ReviewDot` (plus a "step" tag when `node.kind === "step"`).
     - Row 2: the equation, `<div className="overflow-x-auto py-2" style={{fontSize:"1.25rem"}}><Tex tex={equation} display /></div>`. Use the display prop if `Tex` has one; otherwise wrap the tex in `\displaystyle `.
     - Row 3: the role, in small muted text, through `TexText`.
     - Row 4: three labelled groups, each shown only when non-empty, all buttons calling `event.stopPropagation()`:
       - "uses": input chips like EquationNode's (KaTeX symbol, title tooltip, dashed when `inputInactive(id)`), calling `onInput`;
       - "fed by": link pills; a cell link shows `"{step+1} · {title}"` plus its quantities in KaTeX and calls `onCell(id)`; a chapter link shows `"Ch {i+1}"` plus its quantities, with the full title as tooltip, and calls `onChapter(i)`;
       - "feeds": the same as "fed by".
  2. **`StoryNotebook.tsx`.** Props: `{ cells; equations: Map<string,string>; entry: Chip[]; exit: Chip[]; model: ModelOut; currentId: string | null; …the callbacks and per-node look getters StoryCell needs }`. It renders a scroll container (`h-full overflow-y-auto px-6 pt-20 pb-24`) holding a centred column `mx-auto max-w-4xl space-y-3`:
     - a "Comes from" row of chapter link pills (one per entry chip: title plus quantities), shown only when `entry` is non-empty;
     - the cells;
     - a "Used later in" row with one pill per chapter in `exit[0].chapters`, shown only when there is an exit chip.

     Scrolling: when `currentId` changes to non-null, an effect calls `document.getElementById("cell-"+currentId)?.scrollIntoView({block:"center", behavior:"smooth"})`. When the chapter changes, scroll the container to the top.
  3. **`StoryView.tsx`.** Keep its props and its keyboard rules (ignore typing and modifier keys). Remove the layout, canvas and pending-last logic and their imports.
     - `cells = useMemo(() => notebookCells(model, index, graph))`, and `order = cells.map(c => c.id)`.
     - `step` = the index of `nodeId` in `order`, or `null`.
     - `counts` = per chapter, the number of its listed non-input nodes.
     - Arrows use `nextStep`:
       - in the same chapter, `navigate({node: order[next.step] ?? null})`;
       - in another chapter with `step === null`, `navigate({chapter, node: null})`;
       - in another chapter with a step, compute that chapter's `topoOrder(chapterGraph(model, index, id))` and `navigate({chapter: id, node: thatOrder[next.step]})`.
     - `mark`: for the current cell's `fedBy` cell links, `"source"`; for its `feeds` cell links, `"consumer"`.
     - Keep the equation lookup, branch title, `isActive`/`allActive` rules, the note focus, the input-click behaviour (`navigate({node: inputId})`), and the details panel for a chapter cell or a used input.
     - Render `StoryNotebook` at `absolute left-0 top-0 bottom-0 right-[25rem]`, with `StoryBar` and `StoryAside` placed as now.
     - Clicking a cell makes it current (`navigate({node: id})`). A cell link does the same. A chapter link calls `navigate({chapter, node: null})`.
     - Pass `StoryBar` `steps = order.length`.
  4. In `storySteps.ts`, delete `stepOrder`, `edgeLook`, `EdgeLookKind` and the `ChapterLayout` import. Delete the six files listed above. Run `pnpm remove elkjs`.
- **Acceptance criteria**:
  - [ ] `grep -rn "elkjs\|chapterLayout\|StoryCanvas\|StoryNodes\|StoryEdge\|useChapterLayout\|edgeLook\|stepOrder" web/src web/package.json` → no output.
  - [ ] lint, typecheck and tests pass.
  - [ ] The Explore files show no diff.
- **Verify**:
  - `pnpm lint && pnpm typecheck && pnpm test` → exit 0;
  - from the repo root, `git diff --stat -- web/src/components/model/ModelCanvas.tsx web/src/components/model/flow.ts web/src/lib/model/layout.ts web/src/lib/model/lighting.ts web/src/components/model/ExplorePanel.tsx web/src/test/modelFixture.ts` → empty.
- **Don't**:
  - Edit files not listed.
  - Edit the tests written by T1.
  - Change `StoryBar.tsx`, `StoryAside.tsx`, `LegendCard.tsx` or `ModelWorkspace.tsx` (their props stay as they are).
  - Run git commands.

### T4: Rewrite the Story docs

- **Model**: (orchestrator, trivial)
- **Depends on**: none
- **Files**: `docs/SPEC.md`, `docs/DECISIONS.md`
- **Instructions**:
  - In `docs/SPEC.md`, replace the Story sentences of the `## Equation model` App bullet (from `Story draws one chapter at a time:` through `the current node's details.`) with a description of the notebook as in S1–S6.
  - In the Decisions bullet, change `Story lays out each chapter on its own (see App).` to `Story shows each chapter as a notebook of cells (see App).`
  - In `docs/DECISIONS.md`, rewrite the `| Model Story layout |` row: notebook of cells in dataflow order, replacing a per-chapter ELK graph that was built and then rejected after a visual check because the arrows hid the derivation; Explore keeps lane plus order.
- **Verify**:
  - `grep -c "notebook" docs/SPEC.md` → ≥ 1;
  - `grep -c "elkjs" docs/SPEC.md docs/DECISIONS.md` → only the DECISIONS row's history mention;
  - `grep -c "Story draws one chapter at a time" docs/SPEC.md` → 0.

## Execution waves

| Wave | Tasks | Gate |
| --- | --- | --- |
| 1 | T1, T4 | Valid red, appended to `red.md` with the hashes of `storySteps.test.ts` and `notebook.test.ts`; T4's greps pass |
| 2 | T2 | `pnpm exec vitest run src/lib/model` is green; the hashes are unchanged |
| 3 | T3 | lint, typecheck and tests pass; the grep shows no leftover; the Explore diff is empty |

## Final verification

- In `web/`: `pnpm lint && pnpm typecheck && pnpm test` → exit 0. In `api/`: `uv run pytest -m "not slow"` → passes.
- The `red.md` hashes check out.
- Manual (`./dev.sh`, http://localhost:3000/model):
  - [ ] S1: chapter 1 reads top to bottom, and no cell uses one further down.
  - [ ] S2: cells show uses / fed by / feeds, and the links work.
  - [ ] S3: → walks chapter 12 into chapter 13, and ← comes back to chapter 12's last cell; the current cell is centred.
  - [ ] S4: the current cell has a sky ring, its sources a teal bar and its consumers a violet bar.
  - [ ] S5: chapter 22's equations are readable at full size.
  - [ ] S6: the top bar, right panel and both chapter rows work, and Explore is unchanged.

## Closing

1. Run `## Final verification`.
2. Post the done report and wait for the user's checks. Fixes go into the same commit.
3. Set `status: done`.
4. After the go-ahead, post `## Commit`.

## Implementer

Sonnet, high: a component rewrite with state and scrolling.

## Commit

```bash
git add web/src/test/modelFixture.ts \
  web/src/lib/model/chapterGraph.ts web/src/lib/model/chapterGraph.test.ts \
  web/src/lib/model/storySteps.ts web/src/lib/model/storySteps.test.ts \
  web/src/lib/model/notebook.ts web/src/lib/model/notebook.test.ts \
  web/src/components/model/StoryCell.tsx web/src/components/model/StoryNotebook.tsx \
  web/src/components/model/StoryBar.tsx web/src/components/model/StoryAside.tsx \
  web/src/components/model/StoryView.tsx web/src/components/model/LegendCard.tsx \
  web/src/components/model/ModelWorkspace.tsx \
  docs/SPEC.md docs/DECISIONS.md docs/changes/model-story-chapters
git commit -F - <<'EOF'
feat(web): show each Story chapter as a notebook of equations

The /model Story drew all 176 nodes on one graph and dimmed most of
them, so a chapter's chain was hard to see. Story now shows one chapter
at a time as a column of cells in dataflow order: each cell has the full
equation, the inputs it uses, and links to the cells and chapters that
feed it or that it feeds. Arrow keys walk the cells and move on to the
next chapter, marking the current cell's sources and consumers. A top
bar with a chapter path and an always-visible right panel replace the
left column; the Legend becomes a Key button. Explore is unchanged.
EOF
```
