# SAR Simulator

A SAR (Synthetic Aperture Radar) simulator. You design the signal, define the imaging area and follow the processing chain to the final image; every equation is shown behind a "?" button. The API is FastAPI (`api/`), the web app Next.js (`web/`). The specification is `docs/SPEC.md`; decisions are in `docs/DECISIONS.md`.

## Run with Docker

Needs Docker with Compose v2.

```bash
docker compose up --build
```

Open http://localhost:3000. Stop with Ctrl+C, then `docker compose down`.

Other ports: `API_PORT=8001 WEB_PORT=3001 docker compose up --build`. The API URL is built into the web image, so rebuild (`--build`) whenever `API_PORT` changes. The ports listen on 127.0.0.1 only.

## Develop

Needs [uv](https://docs.astral.sh/uv/), Node 24 (`web/.nvmrc`, via [nvm](https://github.com/nvm-sh/nvm)) and pnpm 12 (`packageManager` in `web/package.json`).

```bash
./dev.sh
```

It starts the API on :8000 (with reload) and the web app on :3000 (`API_PORT`/`WEB_PORT` override) and installs the web dependencies on first run. Ctrl+C stops both.

## Test

```bash
(cd api && uv run pytest && uv run ruff check src tests)
(cd web && pnpm lint && pnpm typecheck)
```

## Contributing

Agent and contributor rules are in `AGENTS.md`.
