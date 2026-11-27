# Processing canvas (R-PRC)

The Processing workspace: the block-diagram canvas, its graph, blocks, groups, display, editing and wiring, parameters, the live execution endpoints, caching, per-node timing and the persistence of the graph. The algorithms inside the blocks belong to the focusing area; the Raw data block, background jobs and the point-target analysis views belong to their own areas.

## Requirements

### Graph and topology

- **R-PRC-01** THE SYSTEM SHALL show the Processing workspace as a block-diagram canvas on which the user wires processing blocks into a graph.
- **R-PRC-02** THE SYSTEM SHALL represent the processing as a directed acyclic graph with fan-out only, in which the Raw data node is the one source and takes no input and every other node has exactly one data input.
- **R-PRC-03** THE SYSTEM SHALL accept at most 32 blocks in a graph, a group counting each of its blocks.
- **R-PRC-04** IF a graph sent to POST /processing/run or POST /processing/image is empty, has more than 32 nodes, repeats a node id, names an unknown block, does not have exactly one source, gives the source an input, leaves a node without an input or reading an unknown node, leaves a node unreachable from the source (a cycle) or joins incompatible domains THEN THE SYSTEM SHALL reject it with 422.
- **R-PRC-05** IF a node reads an analysis block THEN THE SYSTEM SHALL reject the graph with 422.
- **R-PRC-06** WHEN a graph is sent to the API THE SYSTEM SHALL send only the part of the graph connected to Raw data, with each group expanded into its blocks, and show every other node as "Not connected".

### Blocks and domains

- **R-PRC-07** THE SYSTEM SHALL provide processing blocks as stages that take and return processing data, a complex64 matrix (rows azimuth, columns range) with the sampling and domain of each axis.
- **R-PRC-08** THE SYSTEM SHALL assign every block one category among source, transform, range, azimuth and analysis.
- **R-PRC-09** THE SYSTEM SHALL declare for every block, per axis, the domain (time or frequency) that it accepts and the domain that it produces, an undeclared accepted domain meaning any domain and an undeclared produced domain meaning the input domain.
- **R-PRC-10** THE SYSTEM SHALL provide the range and azimuth FFT and IFFT as blocks, so that intermediate results such as the range-Doppler image are visible.
- **R-PRC-11** THE SYSTEM SHALL treat an analysis block as a sink that returns a report instead of processing data and that no block may read.
- **R-PRC-12** IF the user draws a wire that would join incompatible domains, make a loop, enter Raw data or leave a sink THEN THE SYSTEM SHALL create no wire and show a hint with the reason.
- **R-PRC-13** WHERE a wire is refused for incompatible domains THE SYSTEM SHALL word the hint as the block title followed by `needs <axis> <domain>, got <axis> <domain>.` and the block to add, for example "Range matched filter needs range frequency, got range time. Add a Range FFT before it.".

### Groups

- **R-PRC-14** THE SYSTEM SHALL present a registered pipeline of blocks, one complete algorithm, as a collapsible group node, and list the registered pipelines as "Algorithms" in the palette.
- **R-PRC-15** THE SYSTEM SHALL register a pipeline only when it is a linear chain of registered blocks, none a source or an analysis block, each accepting the domains that the previous block produces, and ending in the domains the pipeline declares.
- **R-PRC-16** WHEN the user expands or collapses a group THE SYSTEM SHALL show or hide its blocks inline in a frame and move the nodes to its right by the change in width.
- **R-PRC-17** THE SYSTEM SHALL show a thumbnail on every inner block of an expanded group and on a collapsed group the thumbnail of its last block.
- **R-PRC-18** WHEN the user clicks an inner block of an expanded group THE SYSTEM SHALL open its views and parameters in the details panel.
- **R-PRC-19** WHEN the user edits an inner block of a group THE SYSTEM SHALL mark the group "custom".
- **R-PRC-20** WHEN the user presses "Restore defaults" on a custom group THE SYSTEM SHALL reset its blocks to the pipeline's default parameters and clear the mark.
- **R-PRC-21** WHEN the user presses "Ungroup" THE SYSTEM SHALL replace the group with its blocks as ordinary wired top-level nodes in a row.
- **R-PRC-22** THE SYSTEM SHALL refuse to wire an inner block of an expanded group.

### Display and zoom

- **R-PRC-23** THE SYSTEM SHALL show every node as a viridis dB magnitude image scaled from 0 to -40 dB below the peak of the node's whole matrix, decimated by block maximum to at most 1024 pixels per axis.
- **R-PRC-24** THE SYSTEM SHALL show the phase of every node in gray from -pi to pi.
- **R-PRC-25** THE SYSTEM SHALL show the real part of a source node in gray, symmetric about zero.
- **R-PRC-26** THE SYSTEM SHALL caption each magnitude plot of a node with a line specific to its block.
- **R-PRC-27** THE SYSTEM SHALL show on every node card the thumbnail of its magnitude, a status dot and a one-line caption with the matrix size and the domain of each axis.
- **R-PRC-28** WHEN the user drags a rectangle on any plot of the node shown in the details panel THE SYSTEM SHALL re-render that window of every plot of the node from POST /processing/image at full resolution, up to 1024 samples per axis.
- **R-PRC-29** WHEN the user presses "Reset zoom" THE SYSTEM SHALL return every plot of the node to the full view.
- **R-PRC-30** THE SYSTEM SHALL fetch the phase and the real part only for the node shown in the details panel and only after the run ends.

### Editing and wiring

- **R-PRC-31** THE SYSTEM SHALL show a floating glass palette that lists the blocks by category and the registered pipelines.
- **R-PRC-32** WHEN the user drops a palette entry on the canvas THE SYSTEM SHALL add the block or group there as an unwired node.
- **R-PRC-33** IF a drop would bring the graph over 32 blocks THEN THE SYSTEM SHALL refuse it and show the hint "At most 32 blocks; a group counts each of its blocks.".
- **R-PRC-34** THE SYSTEM SHALL give each card a grab strip along its side edges, 16 px wide, full height and centred on the edge, with a 14 px round port at mid-height and a sky band while hovered.
- **R-PRC-35** WHEN the user presses anywhere on the right strip of a card THE SYSTEM SHALL start a wire out of that card.
- **R-PRC-36** WHEN the user presses anywhere on the left strip of a card THE SYSTEM SHALL start a wire back to the block that should feed that card.
- **R-PRC-37** THE SYSTEM SHALL show the inner blocks of an expanded group with muted 6 px dots instead of ports.
- **R-PRC-38** WHILE a wire is dragged THE SYSTEM SHALL make the whole card its drop zone, as an input or, when the wire starts at an input port, as an output, ringing in sky the cards that accept the wire and fading the others.
- **R-PRC-39** WHEN a new wire is drawn into a node THE SYSTEM SHALL replace the input of that node.
- **R-PRC-40** WHEN the user clicks a wire THE SYSTEM SHALL select it, drawn in sky above the cards, with a grab dot at each end.
- **R-PRC-41** WHEN the user drags a grab dot onto another card that accepts the wire THE SYSTEM SHALL move that end of the wire to that card.
- **R-PRC-42** WHEN the user drops a grab dot off every card THE SYSTEM SHALL remove the wire.
- **R-PRC-43** IF the user drops a grab dot on a card that refuses the wire THEN THE SYSTEM SHALL keep the wire and show the hint.
- **R-PRC-44** WHEN the user presses Delete or Backspace THE SYSTEM SHALL remove the selected block or wire, except Raw data.
- **R-PRC-45** WHEN the user presses "Reset to default" in the palette and confirms THE SYSTEM SHALL replace the graph with the default graph.

### Parameters

- **R-PRC-46** THE SYSTEM SHALL keep the parameters per block and edit them in the details panel of the selected block.
- **R-PRC-47** THE SYSTEM SHALL give Range matched filter, Azimuth matched filter, Range correlation, Azimuth correlation and Back-projection one "Same as Signal" switch each, on by default.
- **R-PRC-48** WHILE the "Same as Signal" switch of a block is on THE SYSTEM SHALL send the window, Kaiser beta and Taylor parameters of the Signal workspace for the block, and for Range matched filter also its filter design.
- **R-PRC-49** WHEN the user turns a "Same as Signal" switch off THE SYSTEM SHALL copy the values of Signal into the parameters of the block.
- **R-PRC-50** IF a window parameter of a block is outside its range (Kaiser beta 0 to 20, Taylor n-bar 1 to 20 as an integer, Taylor sidelobe level above 0 up to 120 dB, window one of rectangular, kaiser, hamming, hann or taylor) THEN THE SYSTEM SHALL reject the request with 422.
- **R-PRC-51** WHEN the request of the graph has not changed for 300 ms THE SYSTEM SHALL run it.
- **R-PRC-52** THE SYSTEM SHALL keep at most one run request in flight and abort it when the request changes.
- **R-PRC-53** WHILE a run is in progress or has failed THE SYSTEM SHALL keep showing the last good image of every node.
- **R-PRC-54** WHEN the user presses "Re-run without cache" on a live graph THE SYSTEM SHALL send the same request to POST /processing/run with `fresh=true`.

### Execution and caching

- **R-PRC-55** THE SYSTEM SHALL keep the full matrix of each node in an LRU cache keyed by the hash of its upstream (the scenario, the blocks and parameters of its ancestors, and its own).
- **R-PRC-56** THE SYSTEM SHALL keep the rendered views of each node in a cache keyed by the same hash.
- **R-PRC-57** WHEN only a downstream block of a graph changes THE SYSTEM SHALL reuse the cached matrices of its ancestors.
- **R-PRC-58** WHILE a graph is running THE SYSTEM SHALL hold other POST /processing/run and POST /processing/image requests until it ends.
- **R-PRC-59** WHERE `fresh=true` is passed to POST /processing/run THE SYSTEM SHALL recompute every node except Raw data.

### Run endpoint

- **R-PRC-60** THE SYSTEM SHALL take `{scenario, nodes}` on POST /processing/run, the scenario being the raw data model and the nodes a graph whose node kinds are a discriminated union on `block`.
- **R-PRC-61** THE SYSTEM SHALL return one result per node of POST /processing/run in request order: `done` with its views, `error` with a message when its block raised, or `blocked` when a parent failed.
- **R-PRC-62** THE SYSTEM SHALL return with the node results of POST /processing/run the raw data grid (first pulse, number of pulses, first sample, number of range samples, PRF and sampling rate) and the simulated targets.
- **R-PRC-63** IF the scenario of POST /processing/run has an error that POST /stages/raw_data_grid reports THEN THE SYSTEM SHALL reject the run with 422.
- **R-PRC-64** WHEN a node is an analysis block THE SYSTEM SHALL return its `analysis` in place of a `view`.
- **R-PRC-65** WHEN `GET /catalog` is called THE SYSTEM SHALL list the `blocks` with the domains they accept and produce, marking the sinks with `sink`.
- **R-PRC-66** WHEN `GET /catalog` is called THE SYSTEM SHALL list the `pipelines` with their blocks in order and the domains they accept and produce.

### Image endpoint

- **R-PRC-67** THE SYSTEM SHALL take `{scenario, nodes, node, component, rows, cols}` on POST /processing/image.
- **R-PRC-68** THE SYSTEM SHALL draw the `component` `magnitude` (the default) in viridis as dB relative to the peak of the node's whole matrix, `phase` in gray from -pi to pi and `real` in gray symmetric about zero.
- **R-PRC-69** THE SYSTEM SHALL read `rows` and `cols` as optional half-open `[start, stop)` sample windows, the whole axis when omitted, clamp them to the matrix and decimate them to at most 1024 pixels per axis, by block maximum for the magnitude and by subsampling otherwise.
- **R-PRC-70** THE SYSTEM SHALL return `{png, row_start, row_stop, col_start, col_stop, row_stride, col_stride, image_width, image_height, limit}` from POST /processing/image.
- **R-PRC-71** THE SYSTEM SHALL draw the image of POST /processing/image from the matrix that the run cached, compute it again when it was evicted, and cache the PNG in the view cache.
- **R-PRC-72** IF the node is unknown or an analysis block, a window has `start >= stop` or `start < 0`, a window starts past the last sample, or the graph has an error THEN THE SYSTEM SHALL reject POST /processing/image with 422.

### Timing

- **R-PRC-73** THE SYSTEM SHALL attach to every done node a `timing` with `compute_seconds` (the wall time of the block call only), `cached`, `measured_in` (`live` or `job`) and, for Back-projection, `pixels_summed`.
- **R-PRC-74** WHEN a live run serves a node from the cache THE SYSTEM SHALL report `cached` true with the `compute_seconds` of the run that computed it.
- **R-PRC-75** THE SYSTEM SHALL show on each node card its block time, as "2.31 s" or "cached · 2.31 s".
- **R-PRC-76** THE SYSTEM SHALL show on a collapsed group card the sum of the block times of its blocks.
- **R-PRC-77** THE SYSTEM SHALL show on the last image node of each branch the path total of the block times from the block after Raw data, with a note for cached nodes and for a mix of live and job times.
- **R-PRC-78** THE SYSTEM SHALL show on a Back-projection card its pixels summed, its time per pixel and, when it summed fewer pixels than the image holds, the estimated time of the full image.

### Persistence

- **R-PRC-79** THE SYSTEM SHALL keep the graph as part of the browser scenario.
- **R-PRC-80** THE SYSTEM SHALL start with the default graph Raw data, then the Range-Doppler algorithm group, then Point-target analysis.
- **R-PRC-81** IF the stored graph is inconsistent THEN THE SYSTEM SHALL load the default graph.
- **R-PRC-82** WHEN the user finishes dragging a node THE SYSTEM SHALL write its position to the graph.
- **R-PRC-83** WHEN a node result carries a warning THE SYSTEM SHALL return it as `warning` in the node result and show it as an amber line on the node card and in the details panel.
- **R-PRC-84** THE SYSTEM SHALL show on the Back-projection form a `grid` select; with `ground`, the fields `focus_height` and `pixel_spacing` (blank = auto) and, on a curved track, `subaperture_center` and `subaperture_span` in degrees.
- **R-PRC-85** THE SYSTEM SHALL label a ground view "Ground range u (m)" and "Cross-range v (m)", draw row 0 at the top, and show the header "φ_c = …°, Δφ_s = …°, z_f = … m".
- **R-PRC-86** THE SYSTEM SHALL label the chip axes of a ground image "Ground range u − u₀ (m)" and "Cross-range v − v₀ (m)".

## Assumptions

- The analysis view of the Point-target analysis block (chips, cuts, IRW, PSLR, ISLR, position error, Image SNR card) belongs to the point-target analysis area.
- A real data source has its own Real data node in place of Raw data; its handling belongs to the real data sets area.

Retired: none
