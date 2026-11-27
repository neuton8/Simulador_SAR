# SAR Simulator: specification

What the system does now. Why: `docs/DECISIONS.md`. Equations: `docs/theory/`. Agent rules: `AGENTS.md`.

## Purpose

A SAR (Synthetic Aperture Radar) simulator app for teaching and research. The user designs the transmitted pulse, the antenna and the imaging scene, simulates the raw echo of point targets, and focuses it on a block-diagram canvas of processing steps, inspecting every intermediate image. Every equation the simulator evaluates is visible next to the result it produces, so the user can audit the math end to end. It runs locally today and stays deployable to a remote server (configurable API URL, no hardcoded paths).

## Glossary

- **Scenario**: the one parameter set the browser holds (signal, antenna, scene, targets, flight, link budget, processing graph); every API call carries the part it needs. _Avoid_: project, session
- **Workspace**: one of the four pages of the chain Signal -> Antenna -> Scene -> Processing, each designing one part of the scenario. _Avoid_: tab, step
- **Primitive**: one pure function that evaluates one equation and declares its LaTeX and symbol legend. _Avoid_: helper, formula
- **Stage**: a declarative composition of primitives that an endpoint or a block runs. _Avoid_: step (a Step is a stage's explanation entry)
- **Block**: a stage that takes and returns processing data and is placed on the Processing canvas as a node. _Avoid_: module, operator
- **Processing data**: a complex64 matrix (rows azimuth, columns range) plus the sampling and domain (time or frequency) of each axis.
- **Group**: a collapsible canvas node holding a registered pipeline of blocks, i.e. one complete focusing algorithm. _Avoid_: macro, subgraph
- **Pipeline**: a registered linear chain of blocks with declared accepted and produced domains.
- **Sink**: an analysis block; it returns a report, not processing data, and no block may read it.
- **Raw data**: the demodulated baseband echo of the point targets over one flight; the canvas's one source node. _Avoid_: signal, echo matrix
- **Flight**: the along-track interval `[x_a, x_b]` over which the platform records pulses; Auto or Manual.
- **Trajectory**: the platform's path, `straight` (the default), `circular` or `helical` around the scene centre with the beam steered at it. _Avoid_: orbit, flight path
- **Ground image**: a Back-projection image on a horizontal plane at the focus height, its columns along the ground range away from the platform and its rows along the cross-range of the sub-aperture. _Avoid_: ground grid (the antenna footprint primitive), map
- **Radiometry**: the amplitude model of the raw data, `normalized` (unitless `A_0`) or `radar_equation` (sqrt(W) at the receiver).
- **Presum**: the azimuth low-pass filter and decimation by an integer factor `k` applied inside the Raw data block.
- **Live cap / background cap**: the machine-derived sample limits of a run in the API process and of a background job.
- **Squint**: the angle `theta_rc` between the beam centre and the zero-Doppler plane; positive looks forward.
- **Point-target analysis**: the measurement of a focused target's chip: IRW, PSLR, ISLR, position error, image SNR. _Avoid_: quality check
- **Equation model**: the `/model` graph of every equation the simulator uses, with its Story chapters and review marks.

## Constraints

- Backend Python 3.14 with FastAPI and NumPy/SciPy; frontend Next.js (App Router) in TypeScript; both run on Linux (`/proc`, sysfs).
- One API process (one uvicorn worker) holds the caches; one processing graph and one background job run at a time.
- The browser holds the scenario in `localStorage`; the API stores no scenario.
- All quantities are SI inside the API; the UI converts engineering units at input and display.
- The API returns PNG images and small JSON, never raw arrays.
- Geometry is flat Earth; the platform flies a straight, circular or helical track; point targets sit at a height `z` above the ground plane.

## Success criteria

- The default scenario's centre target focuses with the RDA to an IRW within 25 % of the theoretical resolution in range and azimuth (rho_r = 1.328 m, rho_a = 0.5 m).
- Every primitive used by a stage is a node of the equation model and shows its LaTeX equation behind a "?" button.
- Each built-in preset (UAVSAR excluded) focuses with receiver noise on, every peak within 0.1 IRW of the noise-free run.
- A Raw data output under the live cap runs the default graph in under 15 s on the development machine (4 cores, 7 GiB).
- A Raw data output between the live and background caps completes as a background job and its views open after an API restart.

## Areas

| Area | Prefix | File | Covers |
| --- | --- | --- | --- |
| App shell | APP | `docs/spec/app.md` | Look and feel, navigation, help windows, PNG export, system strip |
| API and state | API | `docs/spec/api.md` | Endpoints, errors, CORS, running, browser scenario storage, catalog, primitive evaluation |
| Signal | SIG | `docs/spec/signal.md` | Signal workspace: chirp design and range compression of one pulse |
| Antenna | ANT | `docs/spec/antenna.md` | Carrier, ideal aperture, phased array, beam pattern, Antenna workspace |
| Scene geometry | SCN | `docs/spec/scene.md` | Scene workspace: geometry model, frame, derived values, 3D view |
| Targets and flight | TGT | `docs/spec/targets.md` | Target placement map and table, flight interval |
| Link budget | LNK | `docs/spec/link-budget.md` | Radiometries, radar equation, noise power, image SNR budget, Link budget card |
| Presets | PRE | `docs/spec/presets.md` | Built-in and saved whole-scenario presets |
| Raw data | RAW | `docs/spec/raw-data.md` | Raw data source block: echo model, grids, limits, receiver noise, presum |
| Processing canvas | PRC | `docs/spec/processing-canvas.md` | Canvas topology, blocks, groups, display, editing, execution, timing |
| Focusing algorithms | FOC | `docs/spec/focusing.md` | RDA, squint correction, time-domain compression, back-projection, benchmark |
| Point-target analysis | PTA | `docs/spec/point-target-analysis.md` | 1D and 2D point-target analysis, phase error, image SNR measurement |
| Background processing | BG | `docs/spec/background.md` | Jobs, chunks, on-disk store, machine limits, scenario lock |
| Equation model | MDL | `docs/spec/model.md` | `/model` app, generated `docs/MODEL.md`, validation, coverage |
| Real data sets | DAT | `docs/spec/datasets.md` | Real raw data sets (ERS-1 scene) listed and processed |

Retired prefixes: none
