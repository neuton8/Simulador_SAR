# Background processing (R-BG)

Graphs whose Raw data output is over the live cap run as a background job in a worker process, out of core, with results stored on disk: the run mode, the job endpoints, chunks, the on-disk store, the machine limits, the scenario lock and the job pill. The blocks and their live behaviour belong to Processing canvas, Raw data and Focusing algorithms.

## Requirements

### Run mode and limits in the run result

- **R-BG-01** WHEN the Raw data output, after presum, has at most `live_limit` samples THE SYSTEM SHALL run the graph live in the API process, in RAM, with zoomable views.
- **R-BG-02** WHEN the Raw data output, after presum, has more than `live_limit` samples THE SYSTEM SHALL return `mode` `background` from `POST /processing/run`, and `live` otherwise.
- **R-BG-03** THE SYSTEM SHALL return `request_key` (sha256 of the request), `raw_samples` (samples of the Raw data output after presum), `live_limit` and `background_limit` (both derived from the machine) with every `POST /processing/run` result.
- **R-BG-04** THE SYSTEM SHALL give a background job the `request_key` of the request it runs, so that a result and a job with the same `request_key` are the same graph.
- **R-BG-05** WHILE `mode` is `background` THE SYSTEM SHALL compute nothing in `POST /processing/run` and return each node as `done` with its stored view or analysis, or as `pending`.
- **R-BG-06** IF the Raw data output is over `background_limit` THEN THE SYSTEM SHALL return the source node as `error` with the cap message and every other node as `blocked`.
- **R-BG-07** THE SYSTEM SHALL return `background_limit` from `POST /stages/raw_data_grid`.
- **R-BG-08** WHEN the graph holds a Back-projection node with region `full` THE SYSTEM SHALL return `mode` `background` whatever the sample count, with `background_reason` `full_backprojection` (`samples` when the output is over `live_limit`).
- **R-BG-88** WHEN the graph holds a Back-projection node with `grid` `ground` whose pixels times sub-aperture pulses exceed 2^27 THE SYSTEM SHALL return `mode` `background` with `background_reason` `long_backprojection`.
- **R-BG-89** THE SYSTEM SHALL save the `ground_grid` record in the `axes.json` of a stored node and read it as null from a node written before it.

### Stored images

- **R-BG-09** WHILE `mode` is `background` THE SYSTEM SHALL serve the stored full-view `phase` or `real` image from `POST /processing/image`.
- **R-BG-10** IF `POST /processing/image` in background mode asks for a window (zoom), for `magnitude` or for an image that was not stored THEN THE SYSTEM SHALL return 422.

### Jobs

- **R-BG-11** WHEN `POST /processing/jobs` receives a `ProcessingRequest` THE SYSTEM SHALL start a worker process that runs the graph block by block and stores every node on disk.
- **R-BG-12** IF the graph of `POST /processing/jobs` fits the live cap or is over the background cap THEN THE SYSTEM SHALL return 422.
- **R-BG-13** IF `POST /processing/jobs` is called while a job runs THEN THE SYSTEM SHALL return 409.
- **R-BG-14** THE SYSTEM SHALL run one job at a time, in a process started with `multiprocessing` `spawn`.
- **R-BG-15** WHEN `POST /processing/jobs?fresh=true` starts a job THE SYSTEM SHALL first delete the graph's stored nodes except the source.
- **R-BG-16** WHEN `GET /processing/jobs/current` is called THE SYSTEM SHALL return the job state (`idle`, `running`, `done`, `error` or `cancelled`), the status of each node, the errors, the block running now and its `progress` (fraction of its chunks done).
- **R-BG-17** WHEN `POST /processing/jobs/current/cancel` is called THE SYSTEM SHALL terminate the worker process.
- **R-BG-18** WHEN a job starts THE SYSTEM SHALL delete the `nodes/.tmp-*` folders and `scratch/` that a cancelled job left.
- **R-BG-19** WHEN the API restarted while a job ran THE SYSTEM SHALL report that job, at the next `GET /processing/jobs/current` or cancel, as `error` with the message "The API restarted while the job ran; finished blocks are kept: press Run in background to continue.".
- **R-BG-20** THE SYSTEM SHALL keep a job running when the browser closes.
- **R-BG-21** IF the worker process dies without writing a status THEN THE SYSTEM SHALL report the job as `error` with the exit code and a hint that the machine probably ran out of memory.
- **R-BG-22** WHEN `GET /processing/store` is called THE SYSTEM SHALL return the store folder, the node count, the bytes in use and the budget in bytes.
- **R-BG-23** WHEN `POST /processing/store/clear` is called THE SYSTEM SHALL delete every stored node.
- **R-BG-24** IF `POST /processing/store/clear` is called while a job runs THEN THE SYSTEM SHALL return 409.
- **R-BG-25** WHEN `GET /processing/machine` is called THE SYSTEM SHALL return the cores, the memory and the free disk of the API machine and the limits derived from them.

### Chunks

- **R-BG-26** THE SYSTEM SHALL give every chunk its row and column offset in the whole matrix and axes that always describe the whole matrix, together with the rows and columns it holds.
- **R-BG-27** THE SYSTEM SHALL process Raw data, Real data, Range FFT, Range IFFT, Range matched filter, Range correlation, Squint correction, RCMC and Azimuth matched filter in chunks of rows, each output row depending only on the same input row.
- **R-BG-28** THE SYSTEM SHALL process Azimuth FFT, Azimuth IFFT and Azimuth correlation in chunks of columns, each output column depending only on the same input column.
- **R-BG-29** THE SYSTEM SHALL run Point-target analysis on the whole input, read from a memmap.
- **R-BG-30** THE SYSTEM SHALL give Back-projection the whole input from a memmap and let it fill its whole output itself while reporting its progress.
- **R-BG-31** THE SYSTEM SHALL take the per-row and per-column values of a block (the Doppler axis of RCMC and azimuth compression, the slow time of Squint correction, the range of RCMC columns) at the chunk's place in the whole matrix.
- **R-BG-32** THE SYSTEM SHALL compute each chunk with the same block function as live mode, slicing its input from disk and writing its output slice.
- **R-BG-33** THE SYSTEM SHALL size a chunk so that 12 copies of its complex64 input fit in `job_ram_bytes / job_threads` bytes, with at least one row or column.
- **R-BG-34** THE SYSTEM SHALL compute the rows `[a, b)` of the Raw data output when the source block receives `output_rows = [a, b)`.

### Corner turn

- **R-BG-35** THE SYSTEM SHALL store a node in the order its block writes: C order for row blocks and Fortran order for column blocks.
- **R-BG-36** WHEN a consumer block needs the other storage order THE SYSTEM SHALL write a turned copy of the input tile by tile (2048 x 2048 samples) into `<root>/scratch/` and delete it when the consumer ends.

### Threads

- **R-BG-37** THE SYSTEM SHALL run the chunks of a block after the first in a thread pool of `job_threads` threads (the physical cores).
- **R-BG-38** THE SYSTEM SHALL set `FFT_WORKERS` to 1 in each chunk of a job and keep it at -1 (every core) in live mode.

### Worker

- **R-BG-39** THE SYSTEM SHALL evaluate the nodes in graph order and skip the nodes already stored.
- **R-BG-40** IF a block raises `ValueError` or `MemoryError` THEN THE SYSTEM SHALL mark its node `error` and its descendants `blocked` and continue with the other branches.
- **R-BG-41** IF the free disk is below 1.1 times the bytes a node would write THEN THE SYSTEM SHALL fail the node with "Not enough disk space for <title>: needs x GiB, y GiB free.".
- **R-BG-42** IF an `ENOSPC` error occurs while a node is written THEN THE SYSTEM SHALL fail the node with "Disk full while writing <title>.".
- **R-BG-43** THE SYSTEM SHALL render the views of a node from the memmap band by band and store them before committing the node.
- **R-BG-44** WHEN a node is stored THE SYSTEM SHALL evict the least recently used nodes down to the store budget, never the keys of this job.
- **R-BG-45** THE SYSTEM SHALL write `progress` (the running block's fraction of chunks done) to the job status at most every 0.5 s.

### Views

- **R-BG-46** WHEN a block ends THE SYSTEM SHALL render and store its magnitude PNG, its phase image and, for a source block, its real-part image, each at most 1024 px per axis.

### Store

- **R-BG-47** THE SYSTEM SHALL keep the store in `SAR_SIM_DATA_DIR`, by default `<repo>/tmp/data`.
- **R-BG-48** WHEN the user runs `docker compose up` THE SYSTEM SHALL bind-mount `./tmp/data` at `/data` for the API.
- **R-BG-49** THE SYSTEM SHALL store a matrix node as `<root>/nodes/<upstream hash>/` with `data.npy` (complex64, C or Fortran order), `axes.json`, `view.json`, `phase.json` and, for a source block, `real.json`.
- **R-BG-50** THE SYSTEM SHALL store a sink node as `<root>/nodes/<upstream hash>/` with `analysis.json`.
- **R-BG-51** THE SYSTEM SHALL keep the job status in `<root>/jobs/<id>.json` and the corner-turn copies of a running job in `<root>/scratch/`.
- **R-BG-52** THE SYSTEM SHALL write a node folder under `.tmp-<key>-<pid>` and rename it when complete, so that a node folder that exists is complete.
- **R-BG-53** THE SYSTEM SHALL keep every stored node across API restarts.
- **R-BG-54** THE SYSTEM SHALL evict stored nodes least recently used first, reading a node refreshing its recency.
- **R-BG-55** WHEN the user presses "Clear stored data" THE SYSTEM SHALL empty the store.

### Machine limits

- **R-BG-56** THE SYSTEM SHALL set `live_samples` to the largest power of two at most `total_ram // (48 * 8)` (RAM in bytes), unless `SAR_SIM_LIVE_SAMPLES` is set.
- **R-BG-57** THE SYSTEM SHALL set `matrix_cache_bytes` to `total_ram // 8`, unless `SAR_SIM_MATRIX_CACHE_BYTES` is set.
- **R-BG-58** THE SYSTEM SHALL set `store_bytes` to `(disk_free(root) + store_used) // 2` (bytes), unless `SAR_SIM_STORE_BYTES` is set.
- **R-BG-59** THE SYSTEM SHALL set `background_samples` to the larger of `live_samples` and the largest power of two at most `store_bytes // 128`, unless `SAR_SIM_BACKGROUND_SAMPLES` is set.
- **R-BG-60** THE SYSTEM SHALL set `presum_input_samples` to `4 * background_samples`, unless `SAR_SIM_PRESUM_INPUT_SAMPLES` is set.
- **R-BG-61** THE SYSTEM SHALL set `job_threads` to the number of physical cores, unless `SAR_SIM_JOB_THREADS` is set.
- **R-BG-62** THE SYSTEM SHALL set `job_ram_bytes` to `max(2**28, available_ram // 4)` bytes, unless `SAR_SIM_JOB_RAM_BYTES` is set.
- **R-BG-63** IF a `SAR_SIM_*` limit override is not a positive integer THEN THE SYSTEM SHALL raise a `ValueError` naming the variable.
- **R-BG-64** THE SYSTEM SHALL recompute the store budget when a job starts and for `GET /processing/store`.
- **R-BG-65** THE SYSTEM SHALL keep the live presum streaming input at `MAX_PRESUM_INPUT_SAMPLES` (2^27 samples) and the `raw_data` sub-grid at `MAX_RAW_SAMPLES` (2^24 samples), whatever the machine.
- **R-BG-66** THE SYSTEM SHALL read the host's RAM and cores in Docker, not the container's cgroup limits.

### Edits and re-runs

- **R-BG-67** THE SYSTEM SHALL run nothing in the background until the user presses "Run in background".
- **R-BG-68** WHEN a job has ended and a node was edited THE SYSTEM SHALL show that node and its descendants as "Not run" and reuse, in the next run, every stored node whose upstream hash is unchanged.
- **R-BG-69** WHEN the user reopens a heavy graph THE SYSTEM SHALL show what is stored without running anything.
- **R-BG-70** WHEN the page reloads while a job runs THE SYSTEM SHALL re-attach to the running job.

### Processing canvas in background mode

- **R-BG-71** WHILE `mode` is `background` THE SYSTEM SHALL offer "Run in background" on the Processing canvas and show the node views as static rasters, without zoom.
- **R-BG-72** THE SYSTEM SHALL show a bar under the Processing header with "Run in background", the running block as "Block 3/9: Range IFFT 42 % · 1:05", "Cancel", the stored size and "Clear stored data".
- **R-BG-73** THE SYSTEM SHALL show in a muted line the cores, the RAM, the store budget, the live cap, the background cap and the thread count of the API machine.
- **R-BG-74** THE SYSTEM SHALL show a status dot on each node (queued, running, done, error, blocked or not run) and show each node as soon as it finishes.

### Scenario lock

- **R-BG-75** THE SYSTEM SHALL poll the job app-wide, every 1 s while it runs and every 5 s otherwise, pause while the tab is hidden, fetch again on return, and keep the last state when a poll fails.
- **R-BG-76** WHEN a job started in another tab or before a reload runs THE SYSTEM SHALL lock the scenario in this tab too.
- **R-BG-77** WHILE a job runs THE SYSTEM SHALL disable the Signal, Antenna and Scene fields, target and flight editing on the map, the link budget, adding, deleting and wiring blocks, block params, Ungroup, Restore defaults, Reset to default and loading a preset.
- **R-BG-78** WHILE a job runs THE SYSTEM SHALL keep switching tabs, selecting blocks, viewing results, zoom and pan, the "?" help, saving, deleting, exporting and importing presets, moving blocks, expanding groups and Cancel enabled.
- **R-BG-79** WHILE a job runs THE SYSTEM SHALL drop every scenario write that changes the processing request, and let layout-only edits pass.
- **R-BG-80** THE SYSTEM SHALL never lock the scenario for a live run.

### Job pill

- **R-BG-81** WHILE a job runs THE SYSTEM SHALL show a glass pill fixed at the bottom centre of every page with a progress bar, the running block as "Block 3/9: Range IFFT 42 % · 1:05", "Open Processing" and "Cancel".
- **R-BG-82** WHEN the user presses the pill's "Cancel" THE SYSTEM SHALL ask for a confirmation before cancelling the job.
- **R-BG-83** WHEN a job ends THE SYSTEM SHALL keep showing its outcome in the pill (finished, failed with the error, or cancelled) until the user presses the dismiss button.
- **R-BG-84** THE SYSTEM SHALL keep the dismissed job id in `localStorage` under `sar-sim:dismissed-job`.

### Scene notes on the caps

- **R-BG-85** WHEN the Raw data grid is over the live cap and at most the background cap THE SYSTEM SHALL show an amber note on Target placement that Processing runs it in the background with static views.
- **R-BG-86** WHEN the Raw data grid is over the background cap THE SYSTEM SHALL show a rose note on Target placement to set a presum or shorten the flight.
- **R-BG-87** THE SYSTEM SHALL take the live and background caps shown in Scene from the API.
- **R-BG-90** WHEN a job runs in the background for `long_backprojection` THE SYSTEM SHALL say in the job bar "Ground back-projection over the live work cap (2^27 pixel-pulses): running in the background".

## Assumptions

- Presum stays a suggestion for a heavy graph, never a requirement.
- The "interrupted" outcome of the job pill is the `error` outcome with the API-restart message of R-BG-19.
- "Block 3/9" counts the blocks finished plus the one running over the blocks of the graph.

Retired: none
