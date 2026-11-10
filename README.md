# SAR Simulator

[![CI](https://github.com/neuton8/Simulador_SAR/actions/workflows/ci.yml/badge.svg)](https://github.com/neuton8/Simulador_SAR/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)
![Node 24](https://img.shields.io/badge/node-24-green.svg)

A SAR (Synthetic Aperture Radar) simulator. You design the signal, define the imaging area and follow the processing chain to the final image; every equation is shown behind a "?" button. The API is FastAPI (`api/`), the web app Next.js (`web/`).

![Signal workspace](docs/images/signal.png)

| Scene | Processing |
| --- | --- |
| ![Scene workspace](docs/images/scene.png) | ![Processing workspace](docs/images/processing.png) |

## Features

- **Signal**: linear FM chirp design (pulse duration, chirp rate, sampling rate), smoothing windows (rectangular, Kaiser, Hamming, Hann, Taylor), DFT versus stationary-phase spectrum, range compression, 1D point-target analysis (IRW, PSLR, ISLR) and the quadratic phase error sweep.
- **Antenna**: the carrier and either an ideal aperture or a phased array with uniform, Taylor, Chebyshev, Kaiser, Hamming, Hann or custom tapers (weights painted on the bars, or copied and pasted as a list); the measured beam, the one-way cuts, the metrics (beamwidth, first null, PSLR, ISLR, taper efficiency, directivity), grating-lobe warnings and the two-way beam pattern.
- **Scene**: side-looking airborne geometry (altitude, velocity, PRF, look and squint angles), point targets on the ground and a 3D view of the acquisition.
- **Processing**: a block-diagram canvas fed by the simulated raw echo: range and azimuth FFT/IFFT, range compression, RCMC, azimuth compression, the Range-Doppler Algorithm and its squinted variant as collapsible groups, and a point-target analysis block (IRW, PSLR, ISLR, position error).
- **Presets**: ten built-in scenarios (airborne X-band, an X-band phased array, squinted C-band cases, a drone, ERS-1/2, RADARSAT-1, UAVSAR), plus your own saved, exported and imported ones.
- **Equations**: every primitive declares its LaTeX equation next to the Python function that computes it, and the web app renders it with KaTeX.

## Run with Docker

Needs Docker with Compose v2.

```bash
docker compose up --build
```

Open http://localhost:3000. Stop with Ctrl+C, then `docker compose down`.

Other ports: `API_PORT=8001 WEB_PORT=3001 docker compose up --build`. The API URL is built into the web image, so rebuild (`--build`) whenever `API_PORT` changes. The ports listen on 127.0.0.1 only.

Background results go to `tmp/data` (bind-mounted at `/data`); run `mkdir -p tmp/data` before the first `docker compose up` so the folder is yours, not root's.

The size limits (live and background caps, store budget, job threads and RAM) follow the host's RAM, cores and free disk, not a container limit: to restrict a container, set `SAR_SIM_LIVE_SAMPLES`, `SAR_SIM_MATRIX_CACHE_BYTES`, `SAR_SIM_STORE_BYTES`, `SAR_SIM_BACKGROUND_SAMPLES`, `SAR_SIM_PRESUM_INPUT_SAMPLES`, `SAR_SIM_JOB_THREADS` and `SAR_SIM_JOB_RAM_BYTES` under `api.environment` in `compose.yaml`.

## Develop

Needs [uv](https://docs.astral.sh/uv/) (it installs Python 3.14 from `api/.python-version`), Node 24 (`web/.nvmrc`, via [nvm](https://github.com/nvm-sh/nvm)) and pnpm 12 (`packageManager` in `web/package.json`).

```bash
./dev.sh
```

It starts the API on :8000 (with reload) and the web app on :3000 (`API_PORT`/`WEB_PORT` override) and installs the web dependencies on first run. Ctrl+C stops both.

## Test

The same checks run in CI on every push to `master` and every pull request.

```bash
(cd api && uv run pytest && uv run ruff check src tests && uv run ruff format --check src tests && uv run lint-imports)
(cd web && pnpm lint && pnpm typecheck && pnpm test)
```

While you work, `cd api && uv run pytest -m "not slow"` skips the tests marked `slow` (1 s or more, or a fixture that is) and runs in about a minute. The commands above and CI run every test.

`cd web && pnpm test` runs the Vitest tests of the pure modules in `web/src/lib/` (each `<module>.test.ts` sits beside its module); `pnpm vitest` reruns them on every save.

After changing an API schema, regenerate the frontend types:

```bash
(cd api && uv run python -m sar_sim.openapi_export ../web/src/lib/api/openapi.json)
(cd web && pnpm gen:api)
```

## Project layout

```
api/            FastAPI backend: primitives -> stages -> pipelines (src/sar_sim/), pytest suite (tests/)
web/            Next.js app: Signal, Antenna, Scene and Processing workspaces and the Model page (src/app/), components, API client, Vitest tests beside the modules of src/lib/
docs/           specification, decision log, README images
compose.yaml    production images of the API and the web app
dev.sh          starts both for development
```

## Documentation

- [docs/SPEC.md](docs/SPEC.md): the specification (architecture, API, workspaces, numerical conventions).
- [docs/MODEL.md](docs/MODEL.md): every equation of the simulator as one connected graph, with the design story (generated).
- [docs/DECISIONS.md](docs/DECISIONS.md): decisions taken and questions still open.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Coding agents follow [AGENTS.md](AGENTS.md).

## Citation

If you use this simulator in research, cite it with the metadata in [CITATION.cff](CITATION.cff) (GitHub's "Cite this repository" button).

## License

[MIT](LICENSE)
