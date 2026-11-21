---
status: superseded
slug: model-story-chapters
created: 2026-11-20
lane: feature
mode: classic
extras: [web-research, tree-of-thought]
---

# Plan: Story chapters as isolated left-to-right graphs on /model

## Context

The `/model` page is too crowded to see what matters. It holds 176 nodes and 493 edges in 10 fixed lanes on a ~3720×2900 px canvas. Every card always shows its full equation, and a 21 rem left column plus a 24 rem right panel cover the canvas. A student following the derivation in Story cannot see the one chain a chapter is about.

The chosen approach applies to Story only. Each chapter becomes its own graph holding only the nodes it lists, laid out by elkjs (layered, left to right) in the browser. Entry chips sit on the left and exit chips on the right, one per neighbouring chapter. A guided step-through (→/←) walks the chapter left to right, and the camera follows each step at readable zoom.

The left column is replaced in Story by a slim top bar (chapter path of 22 dots plus a dropdown) and an always-visible right panel. Explore stays exactly as it is.

## User stories

Fixture used by the automated cases: `web/src/test/modelFixture.ts`, a hand-built `ModelOut` (written by T1):

- Chapters, in order:
  - `c1` "Waveform" = [`i.fs`, `i.tau`, `p.time`, `p.chirp`]
  - `c2` "Compression" = [`p.mf`, `i.beta`, `p.window`, `p.filter`]. The declared order puts `p.mf` before the `p.window` that feeds it.
  - `c3` "Image" = [`p.image`, `p.chirp`]. `p.chirp` is shared; its first chapter is `c1`.
- Kinds: `i.*` are `input`, `p.*` are `primitive`.
- Edges (source → target, quantity), in this order:
  1. `i.fs→p.time t_n`
  2. `i.tau→p.chirp \tau`
  3. `p.time→p.chirp t_n`
  4. `p.time→p.window t_n`
  5. `i.beta→p.window \beta`
  6. `p.chirp→p.mf s(t)`
  7. `p.window→p.mf w`
  8. `p.mf→p.filter H`
  9. `i.fs→p.filter f_s`
  10. `p.filter→p.image S_{rc}`
  11. `p.mf→p.image H`

### S1: A chapter shows only its own nodes

Given the Story view on a chapter, when it opens, then the canvas draws exactly the chapter's listed nodes plus its chips, and no node of any other chapter.
Validation: automated `web/src/lib/model/chapterGraph.test.ts` + manual: open `/model?mode=story&chapter=range_compression` and count 13 cards.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S1.1 | `chapterGraph(fixture, index, "c2").nodes` ids | `["p.mf","i.beta","p.window","p.filter"]` (declared order) | analytic: c2's list | exact |
| S1.2 | `chapterGraph(fixture, index, "c3").nodes` ids | `["p.image","p.chirp"]` (a shared node is drawn in every chapter that lists it) | analytic | exact |
| S1.3 | `chapterGraph(fixture, index, "c2").edges` as `source→target` | `["i.beta→p.window","p.window→p.mf","p.mf→p.filter"]` (edge order) | analytic | exact |

### S2: Chips are grouped per chapter

Given a chapter, when its chips are built:
- out-of-chapter input nodes collapse into one Inputs chip;
- every other out-of-chapter source is grouped into one entry chip per first chapter that lists it;
- every out-of-chapter consumer is grouped into one exit chip per first chapter that lists it;
- quantities are deduplicated in edge order.

Validation: automated `web/src/lib/model/chapterGraph.test.ts`.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S2.1 | `chapterGraph(fixture, index, "c2").entry` | `[{kind:"inputs", chapter:null, quantities:["f_s"]}, {kind:"chapter", chapter:0, quantities:["t_n","s(t)"]}]` (Inputs first, then chapters ascending) | analytic | exact |
| S2.2 | `chapterGraph(fixture, index, "c2").exit` | `[{kind:"chapter", chapter:2, quantities:["S_{rc}","H"]}]` | analytic | exact |
| S2.3 | `chapterGraph(fixture, index, "c3").exit` | `[{kind:"chapter", chapter:1, quantities:["s(t)"]}]` (a later chapter can feed an earlier one) | analytic | exact |
| S2.4 | `chapterGraph(fixture, index, "c2").chipEdges` as `source→target quantities.join(",")` | `["inputs→p.filter f_s", "entry:0→p.mf s(t)", "entry:0→p.window t_n", "p.mf→exit:2 H", "p.filter→exit:2 S_{rc}"]`. Order: entry chips in chip order, then exit chips in chip order; within one chip, by the node's position in the chapter's declared list. | analytic | exact |

### S3: The chapter reads left to right

Given a chapter laid out by `layoutChapter`:
- entry chips sit strictly left of every node, and exit chips strictly right;
- every in-chapter edge runs from its source's right side to its target's left side;
- no two boxes overlap;
- the same input gives the same output.

Validation: automated `web/src/lib/model/chapterLayout.test.ts` + manual: open three chapters and check the flow reads left to right.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S3.1 | every chapter of the fixture | `max(chip.x + chip.width)` over entry chips `<` `min(node.x)` | property: partition order | strict |
| S3.2 | every chapter of the fixture | `max(node.x + node.width)` `<` `min(chip.x)` over exit chips | property: partition order | strict |
| S3.3 | every in-chapter edge of every fixture chapter | `source.x + source.width < target.x`; route starts at x = `source.x + source.width`, ends at x = `target.x` | property: direction RIGHT, DAG | 1 px |
| S3.4 | all boxes of every fixture chapter | no pair intersects | property | 0 |
| S3.5 | `layoutChapter` called twice on c2 | deep-equal results | property: determinism | exact |

### S4: → walks the chapter left to right, then on to the next chapter

Given a chapter, when the user presses → and ←:
- the steps follow the layout order: left to right by layer, top to bottom within a layer;
- the overview (no current step) comes before step 1;
- → after the last step opens the next chapter's overview;
- ← mirrors all of this.

Validation: automated `web/src/lib/model/storySteps.test.ts` + manual: step through chapter 12 and across to chapter 13 with the keyboard.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S4.1 | `stepOrder(layoutChapter(c2))` | `["i.beta","p.window","p.mf","p.filter"]` (differs from the declared order) | analytic: the chain β→window→mf→filter | exact |
| S4.2 | `nextStep({chapter:1, step:null}, +1, counts=[4,4,2])` | `{chapter:1, step:0}` | analytic | exact |
| S4.3 | `nextStep({chapter:1, step:3}, +1, [4,4,2])` | `{chapter:2, step:null}` | analytic | exact |
| S4.4 | `nextStep({chapter:1, step:0}, -1, [4,4,2])` | `{chapter:1, step:null}` | analytic | exact |
| S4.5 | `nextStep({chapter:1, step:null}, -1, [4,4,2])` | `{chapter:0, step:3}` | analytic | exact |
| S4.6 | `nextStep({chapter:2, step:1}, +1, [4,4,2])` and `nextStep({chapter:0, step:null}, -1, [4,4,2])` | unchanged (ends clamp) | analytic | exact |

### S5: Edges show the path and the current step

Given a focus node (the hovered node, else the current step):
- every in-chapter edge is drawn: `in` (bright, labelled) when it enters the focus, `out` (soft) when it leaves it, `faint` otherwise;
- a chip edge is drawn only when it touches the focus;
- with no focus, in-chapter edges are `faint` and chip edges hidden.

Validation: automated `web/src/lib/model/storySteps.test.ts`.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S5.1 | `edgeLook(p.window→p.mf, focus="p.mf")` | `"in"` | analytic | exact |
| S5.2 | `edgeLook(p.mf→p.filter, focus="p.mf")` | `"out"` | analytic | exact |
| S5.3 | `edgeLook(i.beta→p.window, focus="p.mf")` | `"faint"` | analytic | exact |
| S5.4 | `edgeLook(chip entry:0→p.window, focus="p.mf")` | `"hidden"` | analytic | exact |
| S5.5 | `edgeLook(chip entry:0→p.mf, focus="p.mf")` | `"in"` | analytic | exact |
| S5.6 | `edgeLook(p.window→p.mf, focus=null)` and `edgeLook(chip entry:0→p.mf, focus=null)` | `"faint"`, `"hidden"` | analytic | exact |

### S6: Cards are sized for readable equations

Given a node:
- its card width comes from the length of its LaTeX string: ≤ 40 chars → 300 px, ≤ 80 → 400 px, else 500 px;
- equation cards are 96 px tall, input cards 48 px;
- the equation renders at full size in the card, scaled down only if it still overflows.

Validation: automated `web/src/lib/model/chapterLayout.test.ts` + manual: at the follow-camera zoom every equation of chapter 22 reads without zooming further.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S6.1 | `cardSize("primitive", "a".repeat(40))` | `{width:300, height:96}` | analytic | exact |
| S6.2 | `cardSize("primitive", "a".repeat(41))` | `{width:400, height:96}` | analytic | exact |
| S6.3 | `cardSize("primitive", "a".repeat(81))` | `{width:500, height:96}` | analytic | exact |
| S6.4 | `cardSize("input", "")` | `{width:300, height:48}` | analytic | exact |

### S7: Camera: overview first, then follow the step

Given a chapter:
- when it opens, the camera fits the whole chapter;
- when a step becomes current, the camera centres that node at zoom 0.9 (or the overview zoom, if larger), moving smoothly (400 ms);
- nodes never move.

Validation: manual: open chapter 22 (35 nodes) and see the overview. Press → and see the first step centred and readable. Keep pressing and see the camera follow.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S7.1 | open `point_target_analysis_2d` | whole chapter visible | user | visual |
| S7.2 | press → once | first step centred, its equation readable | user | visual |

### S8: Story chrome

Given the Story view:
- the left column is gone;
- a slim top glass bar shows "Chapter n of 22 · title", ‹ › buttons, a row of 22 chapter dots and a chapter dropdown. The current dot is lit, earlier ones are filled, hovering a dot shows its title and clicking it jumps there;
- a right panel always shows the chapter's Decide text and Be-aware notes, then the current step's details. In the overview, with no current step, it shows only the chapter text;
- the Legend is a "Key" button, closed by default.

Validation: manual: open `/model` and check each element. Click dot 15, pick a chapter in the dropdown, open Key and toggle a branch option.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S8.1 | open `/model` | Chapter 1 overview, top bar + 22 dots + right panel, no left column | user | visual |
| S8.2 | click entry chip "Ch 1 · …" in chapter 12 | chapter 1 opens | user | visual |

### S9: Explore is unchanged

Given Explore, then it looks and behaves as before: left column, lanes, search, filters, lineage, and "Show in model" links with `mode=explore&node=`.
Validation: manual: open an equation's "Show in model" link and check that Explore works as before. Also, `git diff --stat` lists no change to `ModelCanvas.tsx`, `flow.ts`, `layout.ts`, `lighting.ts` or `ExplorePanel.tsx`.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S9.1 | `git diff --stat -- web/src/components/model/ModelCanvas.tsx web/src/components/model/flow.ts web/src/lib/model/layout.ts web/src/lib/model/lighting.ts web/src/components/model/ExplorePanel.tsx` | empty | property | exact |

## Decisions

| # | Decision | Choice | Why | Ref |
| --- | --- | --- | --- | --- |
| 1 | What job is the page failing at | Show one chain clearly, everything else on demand | The user follows one quantity or block through the derivation | interview |
| 2 | What "isolated" means | Story draws only the chapter's listed nodes, with entry chips on the left and exit chips on the right | Each step readable on its own, still connected | interview |
| 3 | Explore | Unchanged in this plan | Reference view used less often; its own declutter later | interview |
| 4 | Interaction in a chapter | Full equations; overview first, → walks node by node, then on to the next chapter; ← mirrors; click jumps | Guided "read the derivation" flow | interview |
| 5 | Story panels | Top bar, an always-visible right panel (Decide, Be aware, current-step details), Legend as a Key button; no left column | Frees the canvas | interview |
| 6 | Chip grouping | Inputs chip + one chip per producing / consuming chapter; a node in several chapters is attributed to its first chapter for chips only (it is still drawn in every chapter that lists it) | 34 sources become ~5–8 chips | interview |
| 7 | Chapter layout | C: elkjs 0.12.1 layered, left to right, per chapter (the user picked it over the recommended A) | "The left-to-right flow makes the chapter visible; the student follows a path until a SAR image" | `tree.md`, `mockups/` |
| 8 | Big chapters | Fit the whole chapter on open; the camera follows each step at zoom ≥ 0.9; nodes never move | Overview plus readability for 30–35-node chapters | interview |
| 9 | Chapter path | 22 dots in the top bar plus the dropdown | Makes the road to a SAR image visible | interview |
| 10 | Edges | All in-chapter edges faint; the focus's incoming edges bright and labelled, its outgoing ones soft; chip edges only for the focus; ELK orthogonal routes with rounded corners | Flow visible at a glance, never through a card | interview |
| 11 | Step order | Layout order (layer, then top to bottom); declared order is ELK's tie-break | The camera only moves forward; 24 declared edges point backwards | interview, `build_model()` check |
| 12 | Plan size | One plan, one commit, in waves | Half a Story (new canvas under the old chrome) would be a broken page | interview |
| 13 | ELK loading | `elkjs/lib/elk.bundled.js`, dynamically imported inside `layoutChapter`, main thread, cached per chapter | Probed: works with Next 16.4.3 + Turbopack and in Vitest node; 50–250 ms per chapter; the worker route has Turbopack risk | research |
| 14 | Edge sides | Explicit ports per node (`<id>:in` WEST, `<id>:out` EAST, `FIXED_SIDE`) and partitions 0/1/2 for entry chips / nodes / exit chips | Guarantees right-to-left attachment and chips at the edges | research |

## Out of scope

- Any change to Explore, because its declutter is a later plan.
- API or `/catalog` contract changes, because everything here is derived client-side.
- Removing the now-unused Story code in `ModelCanvas.tsx`, `lighting.ts` and `StoryPanel.tsx`, because S9 keeps Explore's files byte-identical. It is a later cleanup.
- The pending time-domain Model-diagram plan (new primitives and branches), because it is a separate plan. New nodes appear in Story automatically.
- Screens narrower than 1280 px, and mobile.
- ELK in a Web Worker, because Turbopack worker resolution has open bugs and the main thread costs 50–250 ms per chapter, once.
- The Next.js 16.4.3 security advisory upgrade, because it is unrelated.
- Animated re-layout between chapters.

## Risks and open questions

- The biggest chapters (`point_target_analysis_2d` 35 nodes, `backprojection` 30) may make tall layers, so the overview zoom can be low. Mitigation: the follow-camera at zoom ≥ 0.9 (S7). If it still reads badly, add wrapping (`elk.layered.wrapping.strategy: MULTI_EDGE`) in a follow-up. Wrapping is not used now because it breaks the strict left-to-right reading the user chose.
- ELK silently ignores misspelled option keys. Mitigation: all options live in one constant in `chapterLayout.ts`, and S3 asserts the resulting positions.
- ELK output depends on input order. Mitigation: children are always built in chip order, then declared order, and edges in model order (S3.5).
- Card widths are estimated from LaTeX length, not measured. A very wide rendered equation can still be scaled down by `FitTex` inside its card. This is accepted; it is checked by eye in S6.
- 440 KB gzipped of ELK is loaded when Story first lays out a chapter, so the first chapter shows "Laying out…" for a moment.

## Tolerances

None: no test asserts a computed floating-point number beyond integer layout geometry (S3 uses strict inequalities and a 1 px route tolerance).

## Conventions

- Repo root: `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR`. Web app in `web/`. English only. TypeScript strict. Tailwind. Dark theme only. Glass chrome is `GlassPanel` (`web/src/components/glass/GlassPanel.tsx`, prop `radius`); the canvas is opaque (`bg-[var(--color-canvas)]`).
- Import layers (enforced by `pnpm lint`): `src/lib/**` imports neither `components` nor `app`; `src/components/**` does not import `app`. Pure modules (no React, no fetch) live in `web/src/lib/` and need a Vitest `<module>.test.ts` beside them, importing `describe`, `it`, `expect` from `vitest`. Shared fixtures live in `web/src/test/`.
- React Flow is `@xyflow/react` 12.12.0. Node data types must be `type` aliases, not interfaces (React Flow requires `Record<string, unknown>`).
- The model types come from `@/lib/api/client`: `ModelOut`, `ModelNodeOut`, `ModelEdgeOut`, `ModelChapterOut`, `ModelNodeKind`, `PrimitiveOut`, `StageOut`. `indexModel(model)` from `@/lib/model/index` gives `nodes`, `incoming`, `outgoing`, and `chapterOf` (node id → index of the first chapter listing it).
- No `useEffect` may call `setState` synchronously in its body (lint rule `react-hooks/set-state-in-effect`). Set state only from a promise callback or an event handler. Never disable `react-hooks/exhaustive-deps`.
- Shell setup before any `pnpm` command (pnpm needs Node 24): `export PATH="$HOME/.nvm/versions/node/v24.22.0/bin:$PATH" && cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web`.
- Commands (in `web/`): `pnpm lint`, `pnpm typecheck`, `pnpm test`; a single file is `pnpm exec vitest run <path>`.
- Agents never run `git add`, `git commit` or `git push`.

## Tasks

### T1: Write the fixture, the Story tests and the stubs (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: none
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/test/modelFixture.ts` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/chapterGraph.ts` (create, stub)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/chapterGraph.test.ts` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/chapterLayout.ts` (create, stub)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/chapterLayout.test.ts` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/storySteps.ts` (create, stub)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/storySteps.test.ts` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/roundedPath.ts` (create, stub)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/roundedPath.test.ts` (create)
- **Instructions**:
  1. Create `web/src/test/modelFixture.ts` exporting `modelFixture(): ModelOut`:
     - `lanes`: `[{id:"inputs",title:"Inputs"},{id:"signal",title:"Signal"}]`; `branches: []`, `notes: []`, `unplaced: []`, `unused: []`.
     - Nodes, each with `branch:null, group:null, notes:[], param:null, primitive:null, stage:null, step:null, role:"", review:{status:"unreviewed",date:"",note:""}`:
       - `i.fs` ("Sampling rate", input, lane inputs, order 0)
       - `i.tau` ("Pulse duration", input, inputs, 1)
       - `i.beta` ("Kaiser beta", input, inputs, 2)
       - `p.time` ("Time axis", primitive, signal, 0)
       - `p.chirp` ("Chirp", primitive, signal, 1)
       - `p.window` ("Window", primitive, signal, 2)
       - `p.mf` ("Matched filter", primitive, signal, 3)
       - `p.filter` ("Range filtering", primitive, signal, 4)
       - `p.image` ("Image", primitive, signal, 5)
     - Edges, in this exact order, each with `branches: []`, as (source, target, quantity):
       1. (i.fs, p.time, `t_n`)
       2. (i.tau, p.chirp, `\tau`)
       3. (p.time, p.chirp, `t_n`)
       4. (p.time, p.window, `t_n`)
       5. (i.beta, p.window, `\beta`)
       6. (p.chirp, p.mf, `s(t)`)
       7. (p.window, p.mf, `w`)
       8. (p.mf, p.filter, `H`)
       9. (i.fs, p.filter, `f_s`)
       10. (p.filter, p.image, `S_{rc}`)
       11. (p.mf, p.image, `H`)
     - Chapters, each with `decide:"", notes:[]`:
       - `c1` "Waveform", nodes `["i.fs","i.tau","p.time","p.chirp"]`
       - `c2` "Compression", nodes `["p.mf","i.beta","p.window","p.filter"]`
       - `c3` "Image", nodes `["p.image","p.chirp"]`
     - Also export `FIXTURE_EQUATIONS: ReadonlyMap<string,string>`, mapping every `p.*` id to `"x"` and every `i.*` id to `""`.
  2. Create `web/src/lib/model/chapterGraph.ts`. Every function body must be `throw new Error("not implemented")`. It exports:
     ```ts
     export type ChipKind = "inputs" | "chapter";
     export interface Chip { id: string; side: "entry" | "exit"; kind: ChipKind; chapter: number | null; title: string; quantities: string[] }
     export interface ChipEdge { source: string; target: string; quantities: string[] }
     export interface ChapterGraph { chapter: number; nodes: ModelNodeOut[]; edges: ModelEdgeOut[]; entry: Chip[]; exit: Chip[]; chipEdges: ChipEdge[] }
     /** The chapter's own nodes and edges plus its entry/exit chips (see the plan's S1, S2). Chip ids: "inputs", "entry:<chapterIndex>", "exit:<chapterIndex>". */
     export function chapterGraph(model: ModelOut, index: ModelIndex, chapterId: string): ChapterGraph
     ```
  3. Create `web/src/lib/model/chapterLayout.ts` with stubs that throw `new Error("not implemented")`:
     ```ts
     export interface Box { x: number; y: number; width: number; height: number }
     export interface Point { x: number; y: number }
     export interface RoutedEdge { id: string; source: string; target: string; quantities: string[]; chip: boolean; points: Point[] }
     export interface ChapterLayout { nodes: Map<string, Box>; chips: Map<string, Box>; edges: RoutedEdge[]; width: number; height: number }
     export const CHIP_W = 220;
     export const CHIP_H = 56;
     /** Card size: input 300x48; else width 300 (LaTeX length <= 40), 400 (<= 80), 500 (longer), height 96. */
     export function cardSize(kind: ModelNodeKind, equation: string): { width: number; height: number }
     /** ELK layered, left to right; equations maps node id -> LaTeX (missing = ""). */
     export async function layoutChapter(graph: ChapterGraph, equations: ReadonlyMap<string, string>): Promise<ChapterLayout>
     ```
  4. Create `web/src/lib/model/storySteps.ts` with stubs that throw `new Error("not implemented")`:
     ```ts
     export interface StoryPosition { chapter: number; step: number | null }
     export type EdgeLookKind = "in" | "out" | "faint" | "hidden";
     /** Node ids in layout order: layers left to right (a layer = nodes whose x-intervals overlap, swept by x), top to bottom inside a layer. */
     export function stepOrder(layout: ChapterLayout): string[]
     /** One keypress: dir +1 (→) or -1 (←); counts[i] = number of steps of chapter i. */
     export function nextStep(position: StoryPosition, dir: 1 | -1, counts: readonly number[]): StoryPosition
     /** How an edge is drawn for a focus node (hovered, else current step). */
     export function edgeLook(edge: { source: string; target: string; chip: boolean }, focus: string | null): EdgeLookKind
     ```
  5. Create `web/src/lib/model/roundedPath.ts` with a stub that throws `new Error("not implemented")`: `/** SVG path through the points, each interior corner rounded with radius min(r, half of each adjacent segment). */ export function roundedPath(points: readonly Point[], radius: number): string`. Import `Point` from `./chapterLayout`.
  6. Write the tests. Use `modelFixture()` and `indexModel(modelFixture())`. Copy every case of S1, S2, S3, S4, S5 and S6 above verbatim as `it(...)` blocks, with each case ID in the test name. Put S1/S2 in `chapterGraph.test.ts`, S3/S6 in `chapterLayout.test.ts`, and S4/S5 in `storySteps.test.ts`.
     - In S2, compare only the fields named in Expected. Use `toMatchObject` per chip and check the array length.
     - S3 and S4.1 call `await layoutChapter(chapterGraph(model, index, id), FIXTURE_EQUATIONS)` for `c1`, `c2` and `c3`.
     - For S3.3, the route's x is `points[0].x` and `points[points.length-1].x`.
     - For S5, a chip edge is `{source:"entry:0", target:"p.window", chip:true}`.
  7. Add to `roundedPath.test.ts`:
     - R1: `roundedPath([{x:0,y:0},{x:10,y:0}], 8)` === `"M 0 0 L 10 0"`.
     - R2: `roundedPath([{x:0,y:0},{x:20,y:0},{x:20,y:20}], 8)` === `"M 0 0 L 12 0 Q 20 0 20 8 L 20 20"`.
     - R3: `roundedPath([{x:0,y:0},{x:4,y:0},{x:4,y:20}], 8)` === `"M 0 0 L 2 0 Q 4 0 4 2 L 4 20"`. The radius is limited to half the 4 px segment.
     - All three are analytic.
- **Acceptance criteria**:
  - [ ] Every case S1.1–S6.4 and R1–R3 exists as a test whose name contains its ID.
  - [ ] Every test fails with `Error: not implemented`; none fails on import, collection or type errors.
  - [ ] `pnpm typecheck` passes.
- **Verify**: `pnpm exec vitest run src/lib/model/chapterGraph.test.ts src/lib/model/chapterLayout.test.ts src/lib/model/storySteps.test.ts src/lib/model/roundedPath.test.ts` → all tests fail with `not implemented`; `pnpm typecheck` → exit 0.
- **Don't**:
  - Edit files not listed under Files.
  - Implement any function body.
  - Install packages.

### T2: Implement chapterGraph, storySteps and roundedPath

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T1
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/chapterGraph.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/storySteps.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/roundedPath.ts` (modify)
- **Instructions**:
  1. `chapterGraph(model, index, chapterId)`:
     - `chapter` = index of `chapterId` in `model.chapters`.
     - `members` = set of `model.chapters[chapter].nodes`.
     - `nodes` = those ids in declared order, mapped through `index.nodes`; skip unknown ids.
     - `edges` = `model.edges` with both ends in `members`, in model order.
     - For each model edge, in model order:
       - **Entry edge**: the target is in `members` and the source is not.
         - Chip id: `"inputs"` when the source node's `kind === "input"`, else `` `entry:${index.chapterOf.get(source)}` ``.
         - Chip fields: `side:"entry"`. For the inputs chip, `kind:"inputs", chapter:null, title:"Inputs"`. Otherwise `kind:"chapter", chapter:i, title:` `` `Ch ${i+1} · ${model.chapters[i].title}` ``.
         - Append the quantity to the chip's `quantities` if it is not already there.
         - Record a chip edge `{source: chipId, target: edge.target}` and add the quantity to its `quantities` (no duplicates).
       - **Exit edge**: the source is in `members` and the target is not.
         - Chip id: `` `exit:${index.chapterOf.get(target)}` ``, with `side:"exit", kind:"chapter"`, and the same title rule.
         - Record a chip edge `{source: edge.source, target: chipId}`, adding quantities the same way.
     - Sorting:
       - `entry`: the inputs chip first, then chapter chips by ascending chapter.
       - `exit`: by ascending chapter.
       - `chipEdges`: first the entry chip edges in the order of `entry`, then the exit chip edges in the order of `exit`. Within one chip, sort by the position of the chip edge's chapter node (the target for entry, the source for exit) in the declared list.
  2. `stepOrder(layout)`:
     - Take `layout.nodes` entries sorted by `x`, then `y`, then id.
     - Sweep them into layers. Start a new layer when `box.x >= currentLayerMaxRight`, where `currentLayerMaxRight` = max of `x + width` over the layer so far.
     - Sort each layer by `y`, then `x`, and concatenate the ids.
  3. `nextStep({chapter, step}, dir, counts)`. Let `n = counts[chapter]` and `last = counts.length - 1`.
     - `dir = +1`:
       - `step === null` → `{chapter, step: n > 0 ? 0 : null}`
       - `step < n-1` → `step+1`
       - else, if `chapter < last` → `{chapter: chapter+1, step: null}`; else unchanged.
     - `dir = -1`:
       - `step !== null && step > 0` → `step-1`
       - `step === 0` → `{chapter, step: null}`
       - `step === null`: if `chapter > 0` → `{chapter: chapter-1, step: counts[chapter-1] - 1}` (or `null` when that count is 0); else unchanged.
     - Return a new object in every case.
  4. `edgeLook(edge, focus)`:
     - `focus === null` → `edge.chip ? "hidden" : "faint"`
     - `edge.target === focus` → `"in"`
     - `edge.source === focus` → `"out"`
     - otherwise `edge.chip ? "hidden" : "faint"`
  5. `roundedPath(points, r)`:
     - 0 points → `""`; 1 point → `"M x y"`.
     - Otherwise start with `M x0 y0`. For each interior point P with previous A and next B, let `d = min(r, |AP|/2, |PB|/2)`. Emit `L` to the point at distance `d` before P on AP, then `Q Px Py` and the point at distance `d` after P on PB. End with `L` to the last point.
     - Numbers are written with `String(n)` after `Math.round(n*100)/100`, separated by single spaces exactly as in R1–R3.
- **Acceptance criteria**:
  - [ ] All S1, S2, S4.2–S4.6, S5 and R1–R3 tests pass.
  - [ ] S3, S4.1 and S6 still fail with `not implemented`; they belong to T3.
- **Verify**: `pnpm exec vitest run src/lib/model/chapterGraph.test.ts src/lib/model/roundedPath.test.ts && pnpm exec vitest run src/lib/model/storySteps.test.ts -t "S4.[2-6]|S5"` → all pass; `pnpm lint && pnpm typecheck` → exit 0.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files or the fixture written by T1, with any tool, Bash included.
  - Loosen a tolerance.

### T3: Add elkjs and implement layoutChapter and cardSize

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T2
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/package.json` (modify, through pnpm)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/pnpm-lock.yaml` (modify, through pnpm)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/chapterLayout.ts` (modify)
- **Instructions**:
  1. Run `pnpm add elkjs@0.12.1`. The dependency must read exactly `"elkjs": "0.12.1"`, pinned like the others.
  2. `cardSize(kind, equation)`:
     - `kind === "input"` → `{width:300, height:48}`.
     - Otherwise width is 300 if `equation.length <= 40`, 400 if `<= 80`, else 500, with height 96.
  3. Put the ELK options in one constant:
     ```ts
     const ROOT_OPTIONS = {
       "elk.algorithm": "layered",
       "elk.direction": "RIGHT",
       "elk.edgeRouting": "ORTHOGONAL",
       "elk.randomSeed": "1",
       "elk.layered.considerModelOrder.strategy": "NODES_AND_EDGES",
       "elk.partitioning.activate": "true",
       "elk.spacing.nodeNode": "28",
       "elk.layered.spacing.nodeNodeBetweenLayers": "90",
       "elk.layered.spacing.edgeNodeBetweenLayers": "24",
       "elk.padding": "[top=0,left=0,bottom=0,right=0]",
     } as const;
     ```
  4. `layoutChapter(graph, equations)`:
     - Load ELK lazily, once per module: `const { default: ELK } = await import("elkjs/lib/elk.bundled.js")`, kept in a module-level promise, then `new ELK()` once.
     - Build children in this order: the entry chips (in `graph.entry` order), the nodes (in `graph.nodes` order), then the exit chips. Each child has:
       - `id`;
       - `width` and `height`: `CHIP_W`/`CHIP_H` for chips, `cardSize(node.kind, equations.get(node.id) ?? "")` for nodes;
       - `layoutOptions: { "elk.partitioning.partition": "0" | "1" | "2", "elk.portConstraints": "FIXED_SIDE" }` (0 entry, 1 node, 2 exit);
       - `ports: [{ id: id+":in", width:0, height:0, layoutOptions:{"elk.port.side":"WEST"} }, { id: id+":out", width:0, height:0, layoutOptions:{"elk.port.side":"EAST"} }]`.
     - Build edges:
       - In-chapter edges: merge `graph.edges` by (source, target), joining quantities in model order. The id is `` `e:${source}->${target}` ``, with `sources:[source+":out"]`, `targets:[target+":in"]` and `chip:false`.
       - Then each `graph.chipEdges` entry, with id `` `c:${source}->${target}` `` and `chip:true`.
     - Await `elk.layout({ id:"root", layoutOptions: ROOT_OPTIONS, children, edges })`.
     - Read positions into `nodes` (chapter nodes) and `chips` (chip ids). For each edge, `points` = `[section.startPoint, ...(section.bendPoints ?? []), section.endPoint]` from `sections[0]`.
     - `width`/`height` = the root's `width`/`height`.
     - Every returned number must be finite.
  5. Do not cache inside this function. Caching belongs to the React hook in T4.
- **Acceptance criteria**:
  - [ ] All tests in the four test files pass (S1–S6, R1–R3).
  - [ ] `web/package.json` lists `"elkjs": "0.12.1"` under dependencies.
  - [ ] `elkjs` is imported nowhere except by the dynamic `import()` in `chapterLayout.ts`.
- **Verify**: `pnpm test && pnpm lint && pnpm typecheck` → exit 0; `grep -rn "elkjs" src | grep -v "chapterLayout.ts"` → no output.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files or the fixture written by T1, with any tool, Bash included.
  - Loosen a tolerance or change a case's expected value; if S3.3 fails, fix the options or ports, not the test.
  - Use `elk-api` or a Web Worker.
  - Add wrapping options.

### T4: Story canvas: nodes, chips, routed edges, camera and layout hook

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T3
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/model/useChapterLayout.ts` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/model/StoryNodes.tsx` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/model/StoryEdge.tsx` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/model/StoryCanvas.tsx` (create)
  - Read only: `ModelCanvas.tsx`, `EquationNode.tsx`, `InputNode.tsx`, `NodeParts.tsx`, `FitTex.tsx`, `Badges.tsx` and `ModelEdge.tsx` in the same folder, as patterns.
- **Instructions**:
  1. `useChapterLayout.ts`, `"use client"`:
     - Signature: `export function useChapterLayout(graph: ChapterGraph | null, equations: ReadonlyMap<string,string> | null, key: string): ChapterLayout | null`.
     - Keep a module-level `Map<string, Promise<ChapterLayout>>` cache keyed by `key`.
     - In `useEffect`, if `graph` and `equations` are non-null, get or create the promise and `.then` it into state `{key, layout}`, guarding with an `alive` flag.
     - Return `state.key === key ? state.layout : null`.
     - Never call `setState` synchronously in the effect body.
  2. `StoryNodes.tsx`. Define the data types as `type` aliases:
     ```ts
     export type StoryCardData = { title: string; kind: "input" | "primitive" | "step"; equation: string; symbol: string; unit: string; review: ReviewStatus; notes: number; branch: string | null; current: boolean; note: boolean; inactive: boolean; dim: boolean };
     export type StoryChipData = { title: string; quantities: string[]; side: "entry" | "exit"; clickable: boolean };
     export type StoryCardNode = Node<StoryCardData, "storyCard">;
     export type StoryChipNode = Node<StoryChipData, "storyChip">;
     ```
     - **`StoryCard`**: a rounded card, `bg-[#101622] border border-white/15`, filling the node size. It renders `NodeHandles` from `./NodeParts`.
       - Title row: title plus `BranchBadge` (when `branch`), `NoteBadge` and `ReviewDot`.
       - Below: for an equation card, `<FitTex tex={equation} height={56} />` at `fontSize 1em`. Pass a new optional `fontSize` prop only if FitTex already has one; otherwise wrap it in a div with `style={{fontSize:"1.25em"}}`. For an input card: `<Tex tex={symbol}/> · title · unit` on one line.
       - Styles: `current` → `ring-2 ring-sky-400`; `note` → `ring-2 ring-amber-400`; `inactive` → `border-dashed` plus opacity 0.45.
     - **`StoryChip`**: a pill, `border border-dashed border-white/30 bg-[#111826] rounded-full px-3`, of size `CHIP_W`×`CHIP_H`. It shows the title in muted text and the quantities in KaTeX joined by ", ". It renders `NodeHandles`, and shows a pointer cursor when `clickable`.
  3. `StoryEdge.tsx`:
     - Types: `export type StoryEdgeData = { points: Point[]; look: EdgeLookKind; quantities: string[]; inactive: boolean }` and `StoryFlowEdge = Edge<StoryEdgeData, "story">`.
     - Draw `<BaseEdge path={roundedPath(data.points, 8)} …/>`, ignoring React Flow's source/target coordinates.
     - Strokes by look:
       - `in`: `rgba(45,212,191,0.95)`, width 2
       - `out`: `rgba(167,139,250,0.6)`, width 1.5
       - `faint`: `rgba(255,255,255,0.14)`, width 1
     - Dashed `"4 4"` when `inactive`. Return `null` for `hidden`.
     - When `look === "in"`, render the quantities in KaTeX through `EdgeLabelRenderer`, joined by `",\\ "`. Place the label at the midpoint of the last segment (between the last two points), styled like the label in `ModelEdge.tsx`.
  4. `StoryCanvas.tsx`, `"use client"`. It wraps `ReactFlowProvider`.
     - Props:
       ```ts
       { nodes: (StoryCardNode|StoryChipNode)[]; edges: StoryFlowEdge[]; chapterKey: string; current: string | null; onNodeClick(id: string): void; onChipClick(id: string): void; onNodeHover(id: string | null): void; onPaneClick(): void }
       ```
     - React Flow settings: `nodeTypes={{storyCard: StoryCard, storyChip: StoryChip}}`, `edgeTypes={{story: StoryEdge}}`. Nodes are not draggable, connectable or selectable. `colorMode="dark"`, `minZoom 0.1`, `maxZoom 2`, dots background as in `ModelCanvas.tsx`, and `Controls` at bottom-right with `showInteractive={false}`.
     - Camera, with padding `{left:"24px", right:"24px", top:"72px", bottom:"24px"}`:
       - When `chapterKey` changes and `useNodesInitialized()` is true, call `fitView({padding, duration: first ? 0 : 400, maxZoom: 1.1})` once per key, in `requestAnimationFrame` as `ModelCanvas.tsx` does. Remember the resulting `getZoom()` in a ref as the overview zoom.
       - When `current` changes to a non-null id, `setCenter(centreX, centreY, {zoom: Math.max(0.9, overviewZoom), duration: 400})`.
       - Nodes are never repositioned.
     - Events: a click on a card calls `onNodeClick`; a click on a chip calls `onChipClick`; hover over a card calls `onNodeHover(id)` and leaving it calls `onNodeHover(null)`.
- **Acceptance criteria**:
  - [ ] `pnpm lint` and `pnpm typecheck` pass.
  - [ ] No file outside Files is changed. `git diff --stat -- web/src/components/model/ModelCanvas.tsx web/src/components/model/flow.ts web/src/lib/model/layout.ts web/src/lib/model/lighting.ts web/src/components/model/ExplorePanel.tsx` is empty.
- **Verify**: `pnpm lint && pnpm typecheck && pnpm test` → exit 0.
- **Don't**:
  - Edit files not listed under Files (in particular `FitTex.tsx`, `NodeParts.tsx`, `ModelCanvas.tsx`, `flow.ts`).
  - Edit the test files written by T1.
  - Add dependencies.

### T5: Story chrome: top bar with chapter path, right panel, Key

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T1
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/model/StoryBar.tsx` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/model/StoryAside.tsx` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/model/LegendCard.tsx` (modify: one optional prop)
  - Read only: `StoryPanel.tsx`, `DetailsPanel.tsx`, `AuditGuide.tsx` and `ModelWorkspace.tsx` in the same folder, plus `web/src/components/glass/GlassPanel.tsx` and `web/src/components/glass/NavPill.tsx`.
- **Instructions**:
  1. `LegendCard.tsx`: add the optional prop `showAllEdges?: boolean`, default `true`. When it is `false`, do not render the "All edges" switch. Nothing else changes, so Explore renders exactly as before.
  2. `StoryBar.tsx`, `"use client"`. Props:
     ```ts
     { model: ModelOut; chapter: number; step: number | null; steps: number; onChapter(i: number): void; onMode(mode: ModelMode): void; legend: ReactNode }
     ```
     It renders a `GlassPanel radius={20}` holding one row of `h-12` with:
     - ‹ button: `onChapter(chapter-1)`, disabled at 0.
     - The text "Chapter {chapter+1} of {n} · {title}" (semibold title).
     - A muted "step {step+1} / {steps}" when `step !== null`, else "overview".
     - › button: `onChapter(chapter+1)`, disabled at the last chapter.
     - The chapter path: one 10 px round button per chapter with `title` = chapter title and `aria-label` = "Chapter i: title". Styles: current `bg-sky-400`; earlier `bg-white/50`; later `border border-white/30`. Click calls `onChapter(i)`.
     - A `<select>` of all chapters ("i · title") calling `onChapter`.
     - The Story | Explore toggle, using `pillLinkClass` as in `ModelWorkspace.tsx`.
     - A "Key" button that toggles a popover below the bar, showing `legend` inside a `GlassPanel`. It is closed by default, with local `useState` and no localStorage.
  3. `StoryAside.tsx`, `"use client"`. Props:
     ```ts
     { model: ModelOut; index: ModelIndex; chapter: number; note: string | null; onNote(id: string | null): void; details: ReactNode | null; audit: ReactNode }
     ```
     It renders a `GlassPanel radius={20}` with an inner scroll container (`max-h-[calc(100dvh-8.5rem)] overflow-y-auto bg-[#080b12]/60 p-4 rounded-[20px]`) holding, in order:
     - "Decide" (TexText of `chapter.decide`).
     - "Be aware": the note buttons with the same markup and behaviour as in `StoryPanel.tsx`.
     - A divider and `details` when it is non-null; otherwise the muted hint "Press → to walk the chapter step by step."
     - `audit` at the bottom.
- **Acceptance criteria**:
  - [ ] `pnpm lint` and `pnpm typecheck` pass.
  - [ ] `LegendCard` called without `showAllEdges` renders the same JSX as before.
- **Verify**: `pnpm lint && pnpm typecheck` → exit 0; `git diff --stat -- src/components/model/LegendCard.tsx` → only that file, a few lines.
- **Don't**:
  - Edit files not listed under Files.
  - Change `StoryPanel.tsx`, `DetailsPanel.tsx` or `ModelWorkspace.tsx`.
  - Add dependencies.

### T6: Wire Story into the /model workspace

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T4, T5
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/model/StoryView.tsx` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/model/ModelWorkspace.tsx` (modify)
- **Instructions**:
  1. `StoryView.tsx`, `"use client"`.
     - **Props**:
       ```ts
       { model: ModelOut; index: ModelIndex; chapter: number; nodeId: string | null; active: ActiveBranches; base: ActiveBranches; catalog: Map<string, PrimitiveOut> | null; stages: Map<string, StageOut> | null; note: string | null; onNote(id: string | null): void; navigate(next: { mode?: ModelMode; chapter?: string; node?: string | null }, replace?: boolean): void; legend: ReactNode }
       ```
     - **Equations**: `useMemo` a `Map` of node id → LaTeX with the same rule as `flow.ts`.
       - Primitive: `catalog.get(node.primitive)?.equation ?? ""`.
       - Step: `stages.get(node.stage)?.steps.find(s => s.title === node.step)?.equation ?? ""`.
       - Input: `""`.
       - The map is `null` until both `catalog` and `stages` are non-null.
     - **Layout**:
       - `graph = useMemo(() => chapterGraph(model, index, model.chapters[chapter].id))`.
       - `layout = useChapterLayout(graph, equations, model.chapters[chapter].id)`.
       - `order = layout ? stepOrder(layout) : []`.
       - `step = nodeId !== null && order.includes(nodeId) ? order.indexOf(nodeId) : null`.
     - **Pending last step**: ← from an overview lands on the previous chapter's last step before that chapter's layout exists.
       - Keep `pendingLast: string | null` (a chapter id) in state.
       - In an effect: when `layout` is ready, `pendingLast === current chapter id` and `order.length > 0`, call `navigate({node: order[order.length-1]}, true)` and clear `pendingLast` (only inside the guarded branch).
     - **Keyboard**:
       - A `keydown` listener does nothing while typing in INPUT, SELECT or TEXTAREA, or when Alt, Ctrl or Meta is held.
       - ArrowRight/ArrowLeft compute `nextStep({chapter, step}, ±1, model.chapters.map(c => c.nodes.length))`. Use `order.length` for the current chapter, since it equals `nodes.length`.
       - Same chapter → `navigate({node: order[next.step] ?? null})`.
       - Other chapter with `next.step === null` → `navigate({chapter: id, node: null})`.
       - Other chapter with a step → `navigate({chapter: id, node: null})` and `setPendingLast(id)`.
       - `preventDefault` on handled keys.
     - **Focus**: `focus = hovered ?? nodeId`, with `hovered` in local state.
     - **Flow nodes**: every `layout.nodes` box becomes a `storyCard` and every `layout.chips` box a `storyChip`, at `position {x, y}` with `width`/`height` from the box.
       - Card data:
         - `current: id === nodeId`
         - `note: note !== null && node.notes.includes(note)`
         - `inactive: !isActive(node.branch, active)`
         - `branch`: the branch option title, as in `flow.ts`
         - `symbol`/`unit`: from the input's stage param, as in `flow.ts`
       - Chip data: `clickable` is true for `chapter` chips.
     - **Flow edges**: one per `layout.edges` entry, with `type:"story"`, `source`/`target` from the entry, `sourceHandle:"out-right"`, `targetHandle:"in-left"`, and data:
       - `points`, `quantities`;
       - `look: edgeLook({source, target, chip}, focus)`;
       - `inactive`: true when every model edge between that pair fails `allActive(edge.branches, active)`, false for chip edges.
       - Drop edges whose look is `"hidden"`.
     - **Render**, inside a full-size relative container:
       - `StoryCanvas` at `absolute left-0 top-0 bottom-0 right-[25rem]`, with `chapterKey = chapter id` and `current = nodeId` when it is in `order`, else `null`.
       - Node click → `navigate({node: id})`.
       - Chip click → for `entry:<i>`/`exit:<i>` chips, `navigate({chapter: model.chapters[i].id, node: null})`.
       - Pane click → `navigate({node: null})`.
       - `StoryBar` at `absolute top-3 left-3 right-[26rem] z-10`:
         - `onChapter(i)` → `navigate({chapter: model.chapters[i].id, node: null})`;
         - `onMode` → `navigate({mode})`;
         - `steps = order.length`;
         - `legend` passed through.
       - `StoryAside` at `absolute top-3 right-3 bottom-3 w-[24rem] z-10`:
         - `details` = `<DetailsPanel …/>` for `nodeId` (when it is in the chapter), with `onClose` → `navigate({node: null})` and `onSelect` → `navigate({node: id})`;
         - `audit` = `<AuditGuide node={selected} catalog stages/>`.
       - While `layout === null`, a centred muted "Laying out the chapter…".
  2. `ModelWorkspace.tsx`:
     - Extend `navigate` with an optional second argument `replace?: boolean`, which uses `router.replace` instead of `router.push` (same URL builder).
     - In the JSX, when `url.mode === "story"`, return `<div className={FRAME}><StoryView …/></div>`, passing:
       - `chapter`, `nodeId={url.node}`, `active`, `base`, `catalog`, `stages`, `note`;
       - `onNote` as today's `StoryPanel` `onNote`;
       - `navigate`;
       - `legend = <LegendCard … showAllEdges={false}/>`, with the same props as the Explore LegendCard.
     - Otherwise render today's JSX unchanged.
     - In the existing keyboard effect, keep the Escape handling. Make the arrow handling return early for Story (`if (url.mode !== "story" …) return;` becomes `return;` for every non-Escape key). StoryView owns the arrows, and Explore never used them.
     - Remove `StoryPanel` from this file's JSX and imports. `StoryPanel.tsx` itself stays.
     - All other state and Explore props stay as they are.
- **Acceptance criteria**:
  - [ ] `pnpm lint`, `pnpm typecheck` and `pnpm test` pass.
  - [ ] S9.1's `git diff --stat` command prints nothing.
  - [ ] `/model` opens Story at chapter 1 in the overview; `/model?mode=explore` shows the old Explore.
- **Verify**: `pnpm lint && pnpm typecheck && pnpm test` → exit 0. Then, from the repo root, `git diff --stat -- web/src/components/model/ModelCanvas.tsx web/src/components/model/flow.ts web/src/lib/model/layout.ts web/src/lib/model/lighting.ts web/src/components/model/ExplorePanel.tsx` → empty.
- **Don't**:
  - Edit files not listed under Files.
  - Change `urlState.ts`.
  - Change Explore's JSX or props.
  - Delete `StoryPanel.tsx`.

### T7: Document the Story layout in SPEC and DECISIONS

- **Model**: haiku
- **Agent**: principia:executor-fast
- **Depends on**: none
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/docs/SPEC.md` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/docs/DECISIONS.md` (modify)
- **Instructions**:
  1. In `docs/SPEC.md`, section `## Equation model`, bullet `- Decisions:`, replace the exact sentence `Layout is declared as lane plus order; there is no auto-layout.` with `In Explore, layout is declared as lane plus order; Story lays out each chapter on its own (see App).`
  2. In the same section, bullet `- App (`/model`, …)`, replace the exact sentence that starts `Story lights cumulatively:` and ends `Prev/Next and the arrow keys.` with this text:

     `Story draws one chapter at a time: only the nodes the chapter lists, laid out in the browser by elkjs 0.12.1 (layered, left to right, fixed input order, so the same chapter always gives the same picture), with entry chips on the left (one Inputs chip, then one per earlier chapter that produces a quantity it uses, named after the first chapter listing that node) and exit chips on the right (one per chapter that consumes its quantities); a click on a chapter chip opens that chapter. Cards are 300, 400 or 500 px wide by the length of their LaTeX and show the full equation. A chapter opens as an overview fitted to the screen; → walks its nodes in layout order (left to right by layer, top to bottom), the camera centring each at zoom 0.9 or more, and → after the last opens the next chapter; ← mirrors it. All in-chapter edges are drawn faint along ELK's orthogonal routes; the focus node's (hovered, else current) incoming edges are teal and labelled, its outgoing ones violet, and chip edges show only for the focus. Story has no left column: a top bar shows the chapter, ‹ ›, a path of one dot per chapter, a chapter list, the Story | Explore toggle and a Key button (the Legend, closed by default); a right panel always shows Decide, Be aware (a click lights that note's nodes amber) and the current node's details.`
  3. In the same bullet, replace `Edges are drawn only when lit: in Story the chapter's own edges (with quantity labels) and those entering it from earlier chapters (half light); in Explore` with `Edges in Explore are drawn only when lit:`.
  4. In `docs/DECISIONS.md`, add this row to the table, right after the row starting `| Frontend tests (Vitest/Playwright) |`:

     `| Model Story layout | Decided | Story on /model shows one chapter at a time, laid out by elkjs 0.12.1 layered left to right in the browser (elk.bundled.js, lazy-loaded, main thread; the worker route has Turbopack risk), with entry/exit chips per neighbouring chapter and a step-through whose camera follows the current node. Chosen over filtered lanes, a derivation column and notebook cells (docs/changes/model-story-chapters/tree.md) because the left-to-right flow lets a student follow the path to a SAR image. Explore keeps lane plus order. |`
  5. If any exact sentence above is not found verbatim, stop and report BLOCKED with the sentence.
- **Acceptance criteria**:
  - [ ] Each of the three replacements and the new row is present.
- **Verify**:
  - `grep -c "Story lays out each chapter on its own" docs/SPEC.md` → 1
  - `grep -c "Story draws one chapter at a time" docs/SPEC.md` → 1
  - `grep -c "Story lights cumulatively" docs/SPEC.md` → 0
  - `grep -c "^| Model Story layout |" docs/DECISIONS.md` → 1
  - All run from the repo root.
- **Don't**:
  - Edit files not listed under Files.
  - Reword any other line.
  - Edit `docs/MODEL.md` (it is generated).

## Execution waves

| Wave | Tasks (in parallel) | Gate before the next wave |
| --- | --- | --- |
| 1 | T1, T7 | T1's red is valid: every new test fails with `not implemented`, none on import, collection or type errors; recorded in `red.md` with sha256 of the four test files and the fixture. T7's greps pass. |
| 2 | T2, T5 | T2's Verify passes; S3, S4.1 and S6 are still red. T5's lint and typecheck pass. |
| 3 | T3 | `pnpm test` is fully green; the `red.md` hashes are unchanged. |
| 4 | T4 | lint, typecheck and test pass; S9.1's diff is empty. |
| 5 | T6 | lint, typecheck and test pass; S9.1's diff is empty; the app loads `/model`. |

## Final verification

- In `web/`: `pnpm lint && pnpm typecheck && pnpm test` → exit 0.
- `cd api && uv run pytest -m "not slow"` → passes (no backend change; sanity check).
- Automated stories: `pnpm exec vitest run src/lib/model/chapterGraph.test.ts src/lib/model/chapterLayout.test.ts src/lib/model/storySteps.test.ts src/lib/model/roundedPath.test.ts` → all pass (S1–S6).
- S9.1: `git diff --stat -- web/src/components/model/ModelCanvas.tsx web/src/components/model/flow.ts web/src/lib/model/layout.ts web/src/lib/model/lighting.ts web/src/components/model/ExplorePanel.tsx` → empty.
- Manual checklist (the orchestrator shows it to the user and waits for "ok" on every line; run `./dev.sh`, open http://localhost:3000/model):
  - [ ] S1: `/model?mode=story&chapter=range_compression` shows 13 cards and nothing from other chapters.
  - [ ] S3: three chapters read left to right, with entry chips at the far left and exit chips at the far right.
  - [ ] S4: → walks chapter 12 left to right and then opens chapter 13's overview; ← comes back to chapter 12's last step.
  - [ ] S6: at the follow-camera zoom, every equation of chapter 22 reads without zooming further.
  - [ ] S7: chapter 22 opens fitted; → centres the first step, readable; the camera follows.
  - [ ] S8: no left column; the top bar has the chapter, ‹ ›, 22 dots (hover shows titles, click jumps), the dropdown, Story | Explore and Key; the right panel shows Decide, Be aware and the step details; clicking an entry chip opens its chapter.
  - [ ] S9: an equation's "Show in model" link opens Explore exactly as before.

## Closing

1. Run every command of `## Final verification`; stop at the first failure.
2. Frozen tests unchanged: `grep '^sha256: ' docs/changes/model-story-chapters/red.md | sed 's/^sha256: //' | sha256sum -c --quiet` → exit 0, no output.
3. Post the done report (each changed file and what changed; checks run and results; how to check it in the app) and wait for the user's manual checklist "ok" on every line. Any fixes go into the same commit and get a new report.
4. Set `status: done` in this file.
5. After the user's go-ahead, post the `## Commit` block for the user to run (agents never run git add, commit or push).

## Revision after the visual check

The first build was too confusing (input hubs fanning out, orthogonal edges sharing lines, a column of exit chips). With the user's approval:

- **A.** Input nodes are no longer drawn in Story; each card shows the inputs it uses as chips (`ChapterGraph.inputs`); steps count only non-input nodes.
- **B.** Edges are individual beziers from right side to left side (React Flow `getBezierPath`); ELK only places nodes; `roundedPath.ts` was removed.
- **C.** One "Used later in" exit chip with a clickable link per consuming chapter; entry chips stay one per chapter, with no Inputs chip.

The stories and cases above are the original ones. The tests now assert the revised values (S1.1, S1.3, S2.1–S2.5, S3.3, S4.1, S6.1–S6.3), recorded in `red.md`.

## Implementer

Sonnet, high: the canvas, async layout and state logic (the hardest row of `docs/PLANNING_TEMPLATE.md`). Tasks name their own executors; T7 is mechanical (Haiku).

## Commit

```bash
git add web/package.json web/pnpm-lock.yaml \
  web/src/test/modelFixture.ts \
  web/src/lib/model/chapterGraph.ts web/src/lib/model/chapterGraph.test.ts \
  web/src/lib/model/chapterLayout.ts web/src/lib/model/chapterLayout.test.ts \
  web/src/lib/model/storySteps.ts web/src/lib/model/storySteps.test.ts \
  web/src/components/model/useChapterLayout.ts web/src/components/model/StoryNodes.tsx \
  web/src/components/model/StoryEdge.tsx web/src/components/model/StoryCanvas.tsx \
  web/src/components/model/StoryBar.tsx web/src/components/model/StoryAside.tsx \
  web/src/components/model/StoryView.tsx web/src/components/model/LegendCard.tsx \
  web/src/components/model/ModelWorkspace.tsx \
  docs/SPEC.md docs/DECISIONS.md docs/changes/model-story-chapters
git commit -F - <<'EOF'
feat(web): show each Story chapter as its own left-to-right graph

The /model Story drew all 176 nodes and dimmed most of them, so a
chapter's chain was hard to see. Story now draws one chapter at a time,
laid out by elkjs (layered, left to right) with entry and exit chips per
neighbouring chapter. Arrow keys walk the chapter in layout order while
the camera follows the current node, then move on to the next chapter.
A top bar with a chapter path and an always-visible right panel replace
the left column; the Legend becomes a Key button. Explore is unchanged.
EOF
```
