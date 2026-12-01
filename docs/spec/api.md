# API and state (R-API)

The HTTP API as a whole (endpoint list, request shape, errors, caching, CORS, running), the browser scenario store and the catalog. The behaviour of each endpoint's result belongs to the area of its stage.

## Requirements

### Endpoints and requests

- **R-API-01** THE SYSTEM SHALL serve `GET /catalog`, `POST /primitives/{name}/evaluate`, `POST /stages/{signal_design, point_target_analysis, phase_error_analysis, scene_geometry, antenna_pattern, antenna_design, link_budget, raw_data_grid}`, the `/processing/*` endpoints, `GET /datasets` and `GET /system`.
- **R-API-02** THE SYSTEM SHALL take every request body in SI units (Hz, s, m, m/s, rad).
- **R-API-03** THE SYSTEM SHALL group scenario fields in requests as `platform`, `antenna`, `chirp`, `hardware`, `radiometry`, `targets`, `flight` and `trajectory`, each validated by its parameter object.
- **R-API-04** THE SYSTEM SHALL take `{platform, antenna, chirp, broadening_factor, trajectory}` in `scene_geometry`, `{platform, antenna}` in `antenna_pattern`, `{antenna}` in `antenna_design`, `{platform, antenna, chirp, hardware, rcs, trajectory}` in `link_budget` and `{chirp, ...}` with the window and analysis settings at the top level in the Signal stages.
- **R-API-05** THE SYSTEM SHALL take `RawDataParams` `{platform, antenna, chirp, hardware, radiometry, targets, flight, trajectory}` as the processing scenario, with `hardware` optional (defaults), `radiometry` `normalized` by default, 1 to 16 `targets`, `flight` `{start, stop}` or null for Auto, and `trajectory` `{kind, radius, start_angle, arc_span, pitch}` or null for a straight track.
- **R-API-06** IF a pulse holds more than 16384 samples (`pulse_duration * sampling_rate`) THEN THE SYSTEM SHALL return 422.
- **R-API-07** IF a stage raises a domain `ValueError` THEN THE SYSTEM SHALL return 422 with `{"detail": str}`.
- **R-API-08** THE SYSTEM SHALL return 1D stage results as JSON profiles: complex data split into real and imaginary parts, magnitude in dB, and phase in radians (null outside the band).
- **R-API-09** THE SYSTEM SHALL cache stage intermediates keyed by a hash of their params.
- **R-API-10** THE SYSTEM SHALL read the allowed CORS origins from `SAR_SIM_CORS_ORIGINS` (comma-separated, default `http://localhost:3000`) and allow only GET and POST.
- **R-API-11** THE SYSTEM SHALL read the API URL of the web app from `NEXT_PUBLIC_API_URL`.
- **R-API-12** THE SYSTEM SHALL write its OpenAPI schema with `python -m sar_sim.openapi_export <path>`, from which the frontend API types are generated.
- **R-API-29** WHEN a scenario has no trajectory, a null one or `{kind: "straight"}` THE SYSTEM SHALL serialise and hash it exactly as a scenario without the `trajectory` field and without the targets' zero `height`.
- **R-API-30** THE SYSTEM SHALL leave each of `grid`, `subaperture_center`, `subaperture_span`, `focus_height` and `pixel_spacing` out of a Back-projection node's params dump while it holds its default.

### System status

- **R-API-13** WHEN `GET /system` is called THE SYSTEM SHALL return the hostname, total and available RAM, the resident memory of the API process and of the running background worker, and the GPUs of the API machine, read at each call without a cache.
- **R-API-14** THE SYSTEM SHALL read each GPU's vendor and device ids, AMD VRAM and busy percent from `/sys/class/drm`, its name from the `pci.ids` database, and NVIDIA name, VRAM and utilization from `nvidia-smi`.

### Catalog and primitive evaluation

- **R-API-15** WHEN `GET /catalog` is called THE SYSTEM SHALL list every primitive with its LaTeX equation, symbol legend, params, `reference`, `module`, `source` (repo-relative `file:line` of its first decorator line) and `arguments`.
- **R-API-16** THE SYSTEM SHALL describe each primitive argument with its name, kind (`float | int | bool | array`), signature default, declared symbol and unit (null without a Param) and `from_scenario` (a stage Param of that name exists in one unit and the primitive declares none or the same unit).
- **R-API-17** WHEN `GET /catalog` is called THE SYSTEM SHALL list every stage with its `module`, `source` and ordered `steps` (title, text with inline math between `$` signs, optional display equation, the stage's primitives).
- **R-API-18** WHEN `POST /primitives/{name}/evaluate` receives `{arguments}` by name in SI for a primitive whose arguments are all numbers or bools THE SYSTEM SHALL run it and return one value per tuple item (kind `number | complex | boolean | none | array`, display text, the finite value, and for arrays the shape and the first and last 5 values).
- **R-API-19** IF an evaluate request has an array argument, a non-integer int, an int with |n| > 1,000,000, a non-finite number, or an unknown or missing argument THEN THE SYSTEM SHALL return 422.
- **R-API-20** IF an evaluate request names an unknown primitive THEN THE SYSTEM SHALL return 404.

### Browser scenario

- **R-API-21** THE SYSTEM SHALL hold one scenario in the browser (`signal`, `scene`, `antenna`, `targets`, `flight`, `trajectory`, `link`, `graph`, `simulatedBackup`) persisted in `localStorage` under `sar-sim:scenario:v10`.
- **R-API-22** WHEN `sar-sim:scenario:v10` is missing THE SYSTEM SHALL read the newest of `v9`, `v8`, `v7`, `v6`, `v5`, `v4`, `v3` and `v2` once and migrate it (the v5 scene's carrier and antenna into `antenna`; a v8 scenario loads with no simulated backup; a v9 or older scenario loads with the straight trajectory of R-API-32).
- **R-API-23** WHEN a stored scenario or preset has no `link` THE SYSTEM SHALL load it with `radiometry: normalized` and the default hardware.
- **R-API-24** WHEN a stored target has no `rcsDbsm` THE SYSTEM SHALL give it 10 dBsm.
- **R-API-25** IF a stored scenario value is invalid or missing THEN THE SYSTEM SHALL fall back to its default.

### Running

- **R-API-26** WHEN the user runs `./dev.sh` THE SYSTEM SHALL start the API on port 8000 with reload and the web app on port 3000 (`API_PORT`/`WEB_PORT` override), prefix their logs `[api]`/`[web]` and stop both on Ctrl+C or when either exits.
- **R-API-27** WHEN the user runs `docker compose up --build` THE SYSTEM SHALL build and run the production images `api` (one uvicorn worker) and `web` (Next standalone), with ports bound to 127.0.0.1 and `API_PORT`/`WEB_PORT` overrides.
- **R-API-28** THE SYSTEM SHALL bake `NEXT_PUBLIC_API_URL` into the Docker web bundle at build time, so a new `API_PORT` needs `--build`.
- **R-API-31** WHEN `scene_geometry` receives no trajectory, a null one or `{kind: "straight"}` THE SYSTEM SHALL serialise and hash the request exactly as one without the `trajectory` field and return `track` null.
- **R-API-32** WHEN a stored scenario or a saved preset lacks the trajectory or a target's height THE SYSTEM SHALL load the straight trajectory with r_c = 300 m, phi_0 = 0 deg, Delta phi = 360 deg and P = 20 m, and z = 0 m.

## Assumptions

- Bump the scenario key suffix whenever `Scenario` changes shape (convention for agents, kept here until a rules file takes it).

Retired: none
