# Tree of Thought: how a Story chapter is laid out and drawn

**Mode**: parallel on Claude subagents (one Opus agent per branch). Mockups of each branch on the real "Range matched filter" chapter (13 nodes) are in `mockups/` (`*.png`, generated from `*.html`).

## Rubric
| Criterion | Weight |
| --- | --- |
| Only the chapter's nodes drawn; whole chapter fits the screen at readable zoom | 3 |
| Full equations readable without zooming | 3 |
| Step-through (→/←) with a clear current node and followable edges | 3 |
| Entry/exit chips grouped per chapter | 3 |
| Explore unchanged | 3 |
| Stable, deterministic layout; low friction with SPEC ("lane + order, no auto-layout") | 2 |
| Risk (lower is better) | 2 |
| Cost (smaller is better) | 2 |

## Branches

### A: Filtered lanes
New pure `layoutChapter` runs today's lane + order rule on the chapter's nodes only (1-6 lanes, empty lanes dropped). Story cards grow to 360 px with a 56 px equation box; a lane longer than `rowsMax` (7, from the viewport) wraps into sub-columns in order. Entry chips column left, exit chips column right (`chapterStubs`). One `fitView` per chapter; stepping only re-lights, never moves nodes; if the fit zoom is below 0.7 the first → zooms to 0.85 and the camera follows the current node. Separate `toStoryFlow` beside `toModelFlow`; Explore untouched.
Fit check: 15 of 22 chapters fit at zoom ≥ 0.85 without wrapping; pulse_compression and point_target_analysis_2d fit at ~0.6-0.7 (worse on 900 px screens).
Gives up: per-chapter flow-optimised layout; wrapped lanes read top-down then jump columns.

### B: Derivation column
Story becomes a plain DOM scroll column (not React Flow) of wide cards at 1x in declared order; in-chapter edges as SVG brackets in a gutter, nested by interval colouring; sticky entry/exit chip rails; → scrolls the current card into view and draws only its incoming brackets. Shared `ModelCard` extracted from `EquationNode`.
Gives up: lane grouping and 2D parallel structure in Story; chapters over ~10 cards scroll; no pan/zoom.

### C: elkjs per chapter
Add `elkjs@0.12.1` (worker, lazy). Each chapter subgraph plus chip boundary nodes laid out by ELK layered left → right (fixed seed, model order, `FIRST_SEPARATE`/`LAST_SEPARATE` chips). Auto-width cards; second React Flow instance for Story; cached per chapter.
Gives up: hand-declared layout, lane meaning in Story; adds a dependency, an async layout step, and a SPEC amendment.

### D: Notebook cells
No canvas in Story: a document of full-width cells in declared order, each with title, full display equation and "fed by / feeds" chip strips; "Comes from" / "Goes to" sections at top/bottom replace the side chips; right panel kept for Decide, notes, Try equation, code.
Gives up: the visual dataflow shape and the decided left/right chips with drawn edges.

## Scores
| Criterion (weight) | A | B | C | D |
| --- | --- | --- | --- | --- |
| Chapter fits at readable zoom (3) | 2 | 1 | 2 | 2 |
| Full equations readable (3) | 2 | 3 | 3 | 3 |
| Step-through, followable edges (3) | 3 | 3 | 3 | 2 |
| Chips grouped per chapter (3) | 3 | 3 | 3 | 2 |
| Explore unchanged (3) | 3 | 3 | 3 | 3 |
| Stable layout, SPEC friction (2) | 2 | 2 | 1 | 2 |
| Risk (2) | 1 | 2 | 1 | 3 |
| Cost (2) | 2 | 2 | 1 | 2 |
| **Weighted total (max 63)** | **49** | **51** | **48** | **50** |

## Pruned
- None dominated: every branch wins at least one row. C is the weakest (new dependency, async layout, SPEC amendment) without a row it wins alone except auto-width cards.

## Near-ties
All four are within 6%. The choice is a value judgement: **graph shape** (A, C: you see the dataflow in 2D, lanes or layers) vs **reading** (B, D: one card after another, equations at full size, long chapters scroll).

## Hybrid
A + B's readability: A's lane layout for the overview when the chapter opens, and during step-through the camera follows the current node at zoom ≥ 0.85, so the equation in focus is always readable even in the 35-node chapter. This is A's own mitigation made the default.

## Recommendation
A (with the follow-camera hybrid), because it keeps one spatial grammar shared with Explore (lane = domain, top-down = order), adds no dependency and no SPEC fight, and the mockup reads clearly for the typical chapter; B is the alternative if reading equations top to bottom matters more than seeing the dataflow shape.

## Choice
C (elkjs layered), picked by the user over the recommended A: "the left-to-right flow makes the chapter very visible; it makes the student follow a path until a SAR image". A follow-up research pass confirmed elk.bundled.js works with Next 16.4.3 + Turbopack and Vitest, is deterministic for a fixed input order, and pins chips with partitions.
