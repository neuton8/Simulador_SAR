# Red records

## Wave 1 (T1)

`cd api && uv run lint-imports && uv run pytest tests/primitives/geometry/test_real_data.py tests/datasets -q`
lint-imports: 3 kept, 0 broken. pytest: 21 failed, 4 passed (the 4 are the primitive-metadata tests, the decorator is real); all 21 failures are `NotImplementedError`, 0 errors.

sha256: b0ff260334a8199e3362a2ff21311077398e998eed224f7f7085dcdb7334a3ef  api/tests/primitives/geometry/test_real_data.py
sha256: 6419a164440998945883948026ad773be4c9bf044707522a77df4b835dc5a000  api/tests/datasets/conftest.py
sha256: 41b13b076dc57de72f351bf412b2d611424b5ea0971468a0433badce827f34d7  api/tests/datasets/test_format.py
sha256: 97dea8c081c9ff62ba79e5959bf74817503196760af0f014faadaa28066df45e  api/tests/datasets/test_store.py

## Wave 2 (T2)

`cd api && uv run pytest tests/stages/test_real_data.py tests/stages/test_real_data_ers1.py tests/routers/test_datasets.py tests/routers/test_processing_real_data.py -q`
Result: 18 failed, 1 skipped (the ERS-1 module skips without ers1.h5), 0 errors, no import or collection error. Failures: 7 `NotImplementedError` (stage stub), 5 datasets-router tests (404 on `/datasets`, `KeyError: 0` / assertion), 6 processing-router tests (`RuntimeError: coroutine raised StopIteration` from the router's source lookup, which does not know the real_data source yet).

sha256: 0f51c970a01dad9278c70b4c0d7e7a49acce4ba3317fddb957ac1a53948f5e61  api/tests/stages/test_real_data.py
sha256: 204404c2e47317419a51d32dcd916a5ccffac092dbacfb52afa314dc476d92aa  api/tests/stages/test_real_data_ers1.py
sha256: e2158f4da24e2384fc55f2047af93ef20088660ee7bed49044656559d7434703  api/tests/routers/test_datasets.py
sha256: 5ea8d40100ea878dc9e2d12fe90a85b94543ce4eb2601200cb6e297ed906071b  api/tests/routers/test_processing_real_data.py

## Wave 5 (T7)

`cd web && pnpm typecheck && pnpm test` (the Verify's `pnpm test -- --run <paths>` runs the whole suite in this setup)
typecheck: passes. vitest: 2 failed | 309 passed | 17 skipped (Test Files 2 failed | 18 passed). The new tests in `src/lib/datasets/datasetScenario.test.ts` and the `graph with a real data source (S5.3)` block of `src/lib/processing/graph.test.ts` fail with `Error: not implemented` (the `beforeAll` of each describe throws, so its other tests are skipped); every pre-existing test passes.

sha256: cc466d7dd7cc42ab458ffca6faa3bcd957b85fc9c415d2540864c74425a9fd6b  web/src/lib/datasets/datasetScenario.test.ts
sha256: 2fa95229181375c1eb2d5811c6b431194244567b3bc876ad49078bee186d246e  web/src/lib/processing/graph.test.ts
sha256: 9911893ef5f8f53b9552ac052ef468ba06db48bf7ab06559bef14f4d87f1b40a  web/src/test/datasets.ts
