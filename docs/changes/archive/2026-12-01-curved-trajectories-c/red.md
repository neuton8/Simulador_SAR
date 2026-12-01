# Red record: curved-trajectories-c

## T1: Write the scene-track API tests (red)  2026-11-27
$ cd api && uv run pytest tests/stages/test_scene_track.py tests/routers/test_scene_track.py -q
5 stage tests NotImplementedError; 4 router tests AssertionError ("track" missing; equivalent-platform closest_range 370.163 vs 360.555; radius 5 m gives 200, not 422)
9 failed
sha256: 9afee78c84f7d09d2420224af0edf89a41926ad0052aa654f7d639f2bb3bdcd6  api/tests/stages/test_scene_track.py
sha256: fd26f9b54800f282acd41e91a506ccad512b898526afec78c668709fe466a357  api/tests/routers/test_scene_track.py

## T3a: Write the tests of the new pure web modules (red)  2026-11-27
$ cd web && pnpm vitest run src/lib/scenario/trajectory.test.ts src/lib/scene
24 tests: Error: not implemented (stubs)
24 failed
sha256: e2a88a52bb9cec9412ea0772b75622ccb3a0246ba0615b950c9bf9f8f9fc8496  web/src/lib/scenario/trajectory.test.ts
sha256: 5b46ea607018b32f0712d944306f3b2cbe08edf5e99dfdadc23a22f6972d6287  web/src/lib/scene/placement.test.ts
sha256: f4e04681cb3f863ad9951676324785a545ff4dc3a4d1af291a06c3e344c65a28  web/src/lib/scene/curvedModel.test.ts

## T3b: Write the request and target tests (red)  2026-11-27
$ cd web && pnpm vitest run src/lib/scenario/targets.test.ts src/lib/scenario/rawDataParams.test.ts src/lib/scenario/sceneParams.test.ts src/lib/scenario/linkBudget.test.ts
10 new cases AssertionError/TypeError on undefined heightM, height and trajectory
10 failed | 9 passed (pre-existing)
sha256: a010f468852182c612d81d05409d0c1373f01b32e8e40777e1dd9d381f3ea059  web/src/lib/scenario/targets.test.ts
sha256: 7712a59f438d6350a8eb7d833edcf824b051b867a1b60e23a4e7912819d63643  web/src/lib/scenario/rawDataParams.test.ts
sha256: a67af6e181dfbb91af429f7ae55ac603bc450ce55ac620114451aa0edc334ec1  web/src/lib/scenario/sceneParams.test.ts
sha256: 5968777240915e3cbac3f093d3844830599c7ba53c69f649ff71b5fce87820d5  web/src/lib/scenario/linkBudget.test.ts

## T3c: Write the store, data set, model and preset tests (red)  2026-11-27
$ cd web && pnpm vitest run src/lib/scenario/scenarioStore.test.ts src/lib/scenario/presetStore.test.ts src/lib/scenario/presets.test.ts src/lib/datasets/datasetScenario.test.ts src/lib/model/branches.test.ts
19 new cases AssertionError (10 presets, trajectory undefined, STORAGE_KEY undefined, branches straight, applyDataset keeps circular)
19 failed | 29 passed (pre-existing)
sha256: e906fb54e77f3beabfb49d96e59ed36134d8ad19782ea42903aef804198ce5a2  web/src/lib/scenario/scenarioStore.test.ts
sha256: a7c3c81ef1bb2397f68a1f8646cb8ab34d2bffece720c31eff08f5f1b97c531b  web/src/lib/scenario/presetStore.test.ts
sha256: 9720837231aaa6a3d0000d23b59434148215abfed408b928ff38bb99a3c34536  web/src/lib/scenario/presets.test.ts
changed: web/src/lib/scenario/presets.test.ts: the drone presets' graph now runs the Back-projection group (Range correlation first); user's ok 2026-11-27
sha256: a6f44200ca27fee4f3067a9f4788e7a7046e3a3840ce3fe2b3323d6842d10dde  web/src/lib/datasets/datasetScenario.test.ts
sha256: 3dd03b71cdafad4211bf80f333377096473fd153a621c7cd05f2893366110e79  web/src/lib/model/branches.test.ts

## T2: Pin the drone presets on the API side  2026-11-27
$ cd api && uv run pytest tests/routers/test_presets.py -q
passes by design: pins the API side, which plans A and B already support; S2's red is the web side (T3c presets.test.ts)
58 passed
sha256: 5abd88570efc4ec32ae1dd8e47413142300152045d82686c24206ead05c54752  api/tests/routers/test_presets.py
changed: api/tests/routers/test_presets.py: the drone presets' graph now runs the Back-projection group (Range correlation first); user's ok 2026-11-27

