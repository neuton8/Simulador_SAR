---
name: project_conventions
description: Docstring style, testing framework and layout for Simulador_SAR
type: project
---

Docstrings use NumPy style (`Parameters` / `Returns` / `Raises` with underlined headers). Tests are pytest in `api/tests/`, mirroring `api/src/sar_sim/` (e.g. `api/tests/primitives/signal/test_chirp.py`), run with `cd api && uv run pytest`. Functions decorated with `@primitive` must declare `equation` (LaTeX), `symbols` and `params`. The registry (`api/src/sar_sim/core/registry.py`) may not exist yet.

**Why:** decided 2026-10-23 during the project design interview; see `docs/SPEC.md`.
**How to apply:** audit against NumPy style, never switch to Google/reST; generate tests in the mirrored layout; flag primitives missing equation metadata.
