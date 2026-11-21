# Red gate: processor-benchmark

Wave 1 (2026-11-21). API: 7 tests collected in `api/tests/scripts/test_benchmark_processors.py`,
all 7 fail with NotImplementedError raised from the script stubs; no import or collection error.
ruff check and ruff format --check clean.

Deviation accepted (orchestrator): the module-scoped fixture is `samples_once`, a lazy getter
that runs `benchmark(TINY, (64, 128), 1, include_default=True)` once per module, so a stub's
NotImplementedError is raised in the test body (a failure) rather than in setup (an error).

Frozen test files (check: `grep '^sha256: ' red.md | sed 's/^sha256: //' | sha256sum -c --quiet`, from the repo root):

sha256: 02f8450be9f0fa99ca5f62fe413b0fdd8276b178f09c3f84baa23e62b6f99be0  api/tests/scripts/test_benchmark_processors.py
