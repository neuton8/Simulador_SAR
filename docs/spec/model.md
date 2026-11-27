# Equation model (R-MDL)

The `/model` page, the generated `docs/MODEL.md`, the model declaration and its validation and coverage, and the "?" equation windows that link into the model. The equations themselves belong to the areas of their stages.

## Requirements

### Purpose and scope

- **R-MDL-01** THE SYSTEM SHALL draw every equation the simulator uses as one connected block diagram that also tells the design story of a real radar: what a developer decides first, which equations that uses and what to watch out for.
- **R-MDL-02** THE SYSTEM SHALL show equations only in the model, with no live values and no generated data.
- **R-MDL-03** THE SYSTEM SHALL declare the model once in the backend and serve it in `GET /catalog` (`model`) and as the generated page `docs/MODEL.md`.
- **R-MDL-04** THE SYSTEM SHALL write `docs/MODEL.md` with `cd api && uv run python -m sar_sim.model.docs` and never edit it by hand.
- **R-MDL-05** IF `docs/MODEL.md` differs from what the generator writes THEN THE SYSTEM SHALL fail the model docs test.
- **R-MDL-06** THE SYSTEM SHALL give every primitive used by a stage a node of the model.
- **R-MDL-07** THE SYSTEM SHALL list the registered primitives that no stage uses (today `inverse_fourier_transform` and `separable_islr_2d`) in the "Not used by any stage" section of `docs/MODEL.md`.
- **R-MDL-08** THE SYSTEM SHALL draw the model as one graph with one node per equation, each primitive once, in the lanes Inputs, Signal, Antenna, Geometry, Radiometry, Sampling, Echo, Range processing, Azimuth processing and Quality, from left to right.
- **R-MDL-09** THE SYSTEM SHALL give `fourier_transform_axis` and `inverse_fourier_transform_axis` one node per block (Range FFT, Azimuth FFT, Range IFFT, Azimuth IFFT), each naming the block stage it serves.
- **R-MDL-10** THE SYSTEM SHALL declare the layout of Explore as a lane and an order per node.

### Nodes, edges, branches and notes

- **R-MDL-11** THE SYSTEM SHALL make an input node of each parameter set in the Signal, Antenna, Scene, Link budget and Raw data block cards, and of the Point-target analysis block's own chip size, interpolation factor and main-lobe factor (the group Processing blocks).
- **R-MDL-12** THE SYSTEM SHALL make a node of each primitive and of each stage step that carries an equation.
- **R-MDL-13** THE SYSTEM SHALL hold no free-standing equation in the graph and show Stop-and-go, which has no equation, as a note.
- **R-MDL-14** THE SYSTEM SHALL give each node a declared one-sentence role followed by the primitive's docstring summary.
- **R-MDL-15** THE SYSTEM SHALL make a node of each stage step whose equation no primitive holds, among them Doppler band (the azimuth window `W_a`) and Geometric error.
- **R-MDL-16** THE SYSTEM SHALL draw an edge from a source to a target when the target's equation uses the quantity the source produces, with the quantity's LaTeX symbol as the edge's `quantity`.
- **R-MDL-17** THE SYSTEM SHALL put every scenario option in the graph as a branch: trajectory, antenna model, amplitude model, receiver noise, presum, flight, window, matched filter, azimuth window, squint correction, RCMC reference range and azimuth reference range.
- **R-MDL-89** THE SYSTEM SHALL light the `trajectory` branch option of the scenario, `straight`, `circular` or `helical`, and `straight` when the scenario has none.
- **R-MDL-90** THE SYSTEM SHALL put the Back-projection grid in the graph as the branch `backprojection_grid` with the options `zero_doppler` and `ground`.
- **R-MDL-18** THE SYSTEM SHALL light the active branch options in the app and label the branches in `docs/MODEL.md`.
- **R-MDL-19** THE SYSTEM SHALL tag with a branch option the nodes that exist for that one option only and, when a node serves several choices (the window equations feed the matched filter, the azimuth window and the array taper), tag the edges instead.
- **R-MDL-20** THE SYSTEM SHALL let an edge carry several branch tags and treat it as active only when all its tags are active (Sum over targets to Range FFT needs presum off and noise off).
- **R-MDL-21** THE SYSTEM SHALL light, for Window and Matched filter, the Signal choice plus the choice of every Range matched filter block (its own while "Same as Signal" is off), so that two options can be lit.
- **R-MDL-22** THE SYSTEM SHALL treat Squint correction as a block switch, On when the processing graph holds a Squint correction block, counting blocks anywhere in the graph, inside groups too.
- **R-MDL-23** WHEN the graph holds no block of a branch's block THE SYSTEM SHALL light every option of that branch.
- **R-MDL-24** THE SYSTEM SHALL show Zero padding as a note, not as a branch.
- **R-MDL-25** THE SYSTEM SHALL attach assumptions and constraints as notes to the nodes they affect and show them in amber in the app.

### Story

- **R-MDL-26** THE SYSTEM SHALL declare the Story chapters by hand, in the order a radar designer works: Waveform, Pulse compression, Phase error, Carrier and antenna, Geometry and platform, Resolution and synthetic aperture, PRF and timing, Link budget, Raw data and Presum.
- **R-MDL-27** THE SYSTEM SHALL give each hand-declared chapter a Decide text, the nodes it uses and its Be aware notes.
- **R-MDL-28** THE SYSTEM SHALL generate one processing chapter per block, in the merged block order of the registered pipelines, then one per analysis block.
- **R-MDL-29** THE SYSTEM SHALL give a generated chapter the block's title, the Decide text and notes of its `BLOCK_STORIES` entry and the nodes its stage owns (its primitives' nodes and its step and input nodes).
- **R-MDL-30** IF a block has no `BLOCK_STORIES` entry THEN THE SYSTEM SHALL fail `build_model`.

### Review

- **R-MDL-31** THE SYSTEM SHALL hold for each node id a review with a status (`unreviewed`, `ok` or `issue`), a date and a note, and treat a node without an entry as unreviewed.
- **R-MDL-32** THE SYSTEM SHALL take the reviews from `api/src/sar_sim/model/review.py`, which the user edits during audits.

### Validation and coverage

- **R-MDL-33** WHEN `build_model` runs THE SYSTEM SHALL run `validate_model` and raise `ValueError` at the first rule the declarations break.
- **R-MDL-34** IF lane, branch, note, node or chapter ids are not unique THEN `validate_model` SHALL fail.
- **R-MDL-35** IF a lane, node or note title is not made of letters, digits, spaces and hyphens, or a node or note title is not unique (ignoring case), or a node title is reserved THEN `validate_model` SHALL fail.
- **R-MDL-36** IF a node names an unknown lane, param, primitive, step, branch tag or note, or two nodes share a lane and an order, or a node has no role THEN `validate_model` SHALL fail.
- **R-MDL-37** IF a step node's step has no equation, an input node is outside the inputs lane or has an unknown group, or another kind of node is in the inputs lane THEN `validate_model` SHALL fail.
- **R-MDL-38** IF a primitive has several nodes and they do not each name a distinct stage that lists the primitive THEN `validate_model` SHALL fail.
- **R-MDL-39** IF a block branch names an unregistered block or lacks the options `off` and `on`, or a branch has fewer than two distinct options THEN `validate_model` SHALL fail.
- **R-MDL-40** IF an edge has an unknown endpoint, is a self-loop, is declared twice, has no quantity, enters an input, has an unknown branch tag or has two tags of one branch THEN `validate_model` SHALL fail.
- **R-MDL-41** IF a non-input node has no incoming edge or an input has no outgoing edge THEN `validate_model` SHALL fail.
- **R-MDL-42** IF the graph has a cycle THEN `validate_model` SHALL fail.
- **R-MDL-43** IF a chapter lacks a title, a Decide text or a node, or names an unknown node or note, or a node is in no chapter, or a note is cited by no node or chapter THEN `validate_model` SHALL fail.
- **R-MDL-44** IF a review names an unknown node or status, has a date that is not `YYYY-MM-DD`, or has a status other than `unreviewed` without a date THEN `validate_model` SHALL fail.
- **R-MDL-45** IF a primitive used by a stage is neither a node nor in the `NOT_YET_PLACED` allowlist of `tests/model/test_coverage.py` THEN THE SYSTEM SHALL fail the coverage test.

### Equation display ("?")

- **R-MDL-46** THE SYSTEM SHALL show the steps a stage declares, served in `stages[].steps`, in a numbered step-by-step "?" window (`StepsButton`) rendered with KaTeX.
- **R-MDL-47** THE SYSTEM SHALL render the equation and symbol legend of a primitive with KaTeX behind a small "?" button.
- **R-MDL-48** WHERE a primitive of a "?" equation window is a node of the equation model THE SYSTEM SHALL show a "Show in model" link on its entry that opens `/model?mode=explore&chapter=<first chapter>&node=<id>`.

### The /model page

- **R-MDL-49** THE SYSTEM SHALL serve `/model` as an informational page outside the workspace chain.
- **R-MDL-50** THE SYSTEM SHALL draw Explore as a full-viewport read-only React Flow canvas under the navigation with floating glass panels: on the left the Story | Explore toggle with its panel and the Legend, on the right the node details on selection.
- **R-MDL-51** THE SYSTEM SHALL draw all ten lanes, an empty one as a narrow dashed "No nodes yet" column.
- **R-MDL-52** THE SYSTEM SHALL list in the Legend the primitives "Not yet placed" and "Not used by any stage".
- **R-MDL-53** THE SYSTEM SHALL show on a node its title with a review dot (gray unreviewed, teal ok, rose issue), an amber note count, its branch option tag and its equation in small KaTeX, clipped to the node with a fade.
- **R-MDL-54** THE SYSTEM SHALL draw an input as a compact chip with its symbol, title and unit.
- **R-MDL-55** THE SYSTEM SHALL light the scenario's active branch options and draw the nodes and edges of an inactive option dashed and one light level dimmer.
- **R-MDL-56** WHEN the user presses a Legend option button THE SYSTEM SHALL change the view on this page only, never the scenario.
- **R-MDL-57** WHEN the user presses "Reset to scenario" THE SYSTEM SHALL restore the branch options of the scenario.
- **R-MDL-58** THE SYSTEM SHALL let a Legend option button show only that option on this page, although a branch may light several options.
- **R-MDL-59** THE SYSTEM SHALL show Story one chapter at a time as a notebook: a column of full-width cells, one per non-input node the chapter lists, in topological order of the chapter's edges, ties in declared order, so that a cell comes after the cells that feed it.
- **R-MDL-60** THE SYSTEM SHALL show on each Story cell its step number, title and badges, the full equation in display KaTeX, never scaled and scrolling sideways when wide, and its role.
- **R-MDL-61** THE SYSTEM SHALL show on each Story cell three link groups: uses (the input chips it reads), fed by and feeds.
- **R-MDL-62** WHEN the user clicks an input chip of a Story cell THE SYSTEM SHALL show that input's details.
- **R-MDL-63** THE SYSTEM SHALL show in fed by and feeds one link per cell in the chapter, which scrolls to that cell, or per other chapter, named after the first chapter that lists the node, which opens that chapter.
- **R-MDL-64** THE SYSTEM SHALL head the Story page with a "Comes from" row of chapter links and end it with a "Used later in" row.
- **R-MDL-65** WHEN the Story page opens THE SYSTEM SHALL have no current cell.
- **R-MDL-66** WHEN the user presses → THE SYSTEM SHALL make the next cell current and scroll it to the centre, and after the last cell open the next chapter.
- **R-MDL-67** WHEN the user presses ← THE SYSTEM SHALL make the previous cell current, clear the current cell from the first cell, and from a chapter's top open the previous chapter at its last cell.
- **R-MDL-68** THE SYSTEM SHALL draw the current cell with a sky ring, the cells feeding it with a teal left bar and the cells it feeds with a violet one.
- **R-MDL-69** THE SYSTEM SHALL show Story without a left column: a top bar with the chapter, ‹ ›, a path of one dot per chapter, a chapter list, the Story | Explore toggle and a Key button (the Legend, closed by default).
- **R-MDL-70** THE SYSTEM SHALL show in the Story right panel the chapter's Decide, its Be aware notes and the current cell's details.
- **R-MDL-71** WHEN the user clicks a Be aware note THE SYSTEM SHALL light the cells of that note in amber.
- **R-MDL-72** WHEN the user hovers a node in Explore THE SYSTEM SHALL light its direct inputs and outputs.
- **R-MDL-73** WHEN the user clicks a node in Explore THE SYSTEM SHALL tint its whole upstream chain teal and its whole downstream chain violet.
- **R-MDL-74** THE SYSTEM SHALL offer in Explore a search and the review, kind and notes filters.
- **R-MDL-75** THE SYSTEM SHALL let the user collapse a lane in Explore and merge the edges to a collapsed lane at its bar.
- **R-MDL-76** THE SYSTEM SHALL draw Explore edges only when lit: the hovered node's edges, or the selected node's direct input and output edges (teal in, violet out, labelled), and none otherwise.
- **R-MDL-77** THE SYSTEM SHALL draw the edges out of an input only when that input is hovered or selected, and show on each equation card a chip per input it uses (dashed when inactive).
- **R-MDL-78** WHEN the user clicks an input chip on an equation card THE SYSTEM SHALL select that input.
- **R-MDL-79** WHERE the Legend's All edges switch is on THE SYSTEM SHALL draw every other edge faint, the switch being page only and off by default.
- **R-MDL-80** THE SYSTEM SHALL draw a forward edge as a bezier from the right side to the left side, a backward edge as the reverse and a same-lane edge as a bracket in the lane's right gutter.
- **R-MDL-81** THE SYSTEM SHALL show in the details panel the role, the equation and symbol legend (or the stage step, or the input's symbol, unit and a "Set in" link to its workspace), the notes, the review, and clickable Inputs and Outputs lists.
- **R-MDL-82** THE SYSTEM SHALL show "Use in <block>" in the details panel of a per-block node and link the Processing blocks inputs to `/processing`.
- **R-MDL-83** THE SYSTEM SHALL show in the details panel the node's code location (`file:line` with a Copy button; the stage's for step and input nodes).
- **R-MDL-84** THE SYSTEM SHALL show in the details panel of a primitive a Try equation form of its arguments, prefilled from the scenario where `from_scenario` and else with the default.
- **R-MDL-85** WHEN the user runs Try equation THE SYSTEM SHALL call `POST /primitives/{name}/evaluate` and, for a single result, compare it with an Expected value, teal under 1e-6 relative.
- **R-MDL-86** THE SYSTEM SHALL show a "How to audit" pill above the zoom controls that opens the ten manual audit steps, filled in for the selected node with a ready `review.py` entry dated today.
- **R-MDL-87** THE SYSTEM SHALL hold the state in the URL (`?mode=story|explore&chapter=<id>&node=<id>`), so that back, forward and links work.
- **R-MDL-88** WHEN the user opens a bare `/model` THE SYSTEM SHALL open Story at chapter 1.

## Assumptions

- The review dot audits the equation itself (formula, code and wiring), not the values the user sets.
- A new model branch needs a line in `web/src/lib/model/branches.ts` (convention for agents, kept here until a rules file takes it).
- The Story chapters named in R-MDL-26 are the hand-declared ones; the processing chapters follow them.

Retired: none
