# Red gate: processing-timing

Wave 1 (2026-11-20). API: 16 new tests collected, all fail with AssertionError
(timing None / NODE_TIMING missing / timings {} / pixels_summed None); 59 pre-existing pass.
Web: 12 tests in timing.test.ts, all fail with "Error: not implemented"; typecheck and lint clean.

Amended after T2 (orchestrator): S2.2 first ran the RDA with its `pta` sink, so the new child
`pta2` had the same node key as `pta` and was a view-cache hit; the first run now omits `pta`.

Frozen test files (check: `grep '^sha256: ' red.md | sed 's/^sha256: //' | sha256sum -c --quiet`, from the repo root):

sha256: a199494e7fe5678f6dfe42011d373ed643ba45d5a66e91850ca15791cccdbba5  api/tests/routers/test_processing_timing.py
sha256: 25ecda830f2fc572c0c3ad358d98102ae25b43c5a278cf1798c632546dcd3c00  api/tests/background/test_worker.py
sha256: c9e5b100a57fbc493750e82b37047766af9881ca4039f8b0810e85010aad86d1  api/tests/routers/test_processing_background.py
sha256: 9d6fb8d705e5cb39902004850bd93e1329ec0405d94b2ae681a1f29977423fe0  api/tests/stages/test_backprojection.py
sha256: 9b95d9351e94a5083eba08cba7d952323d16e31aff319dc66a7301d889e4fb19  web/src/lib/processing/timing.test.ts
