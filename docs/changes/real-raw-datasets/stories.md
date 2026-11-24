# Stories: real raw-data sets

### S1: The ERS-1 scene focuses with the plain RDA

Given the ERS-1 dataset converted into the datasets directory, when I pick Source = "ERS-1" on the Processing canvas and run the default graph (`real_data -> RDA`), then every node view (raw, range compressed, azimuth FFT, RCMC, azimuth compressed) renders and the final image shows a recognisable scene, visibly sharper than the raw view.

Validation: `uv run pytest -m slow tests/stages/test_real_data_ers1.py` (skips without the dataset) + manual: open the Processing tab, pick ERS-1, look at the final image.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S1.1 chirp sign | ERS-1 rows range-compressed with K = +B/T and K = -B/T | mean peak/mean of K>0 > that of K<0 (measured 3.55 vs 3.14) | property | strict inequality |
| S1.2 focusing | ERS-1, plain RDA | std/mean of the focused magnitude > std/mean of the raw magnitude | property | strict inequality |
| S1.3 checksum | ERS-1 `.h5` written by the converter | sha256 of the samples equals the value in the metadata and the README | property | exact |
| S1.4 Doppler centroid | dataset f_dc = 490.51826 Hz, V_r = 7120.7327 m/s, lambda = 0.056666 m | squint = asin(f_dc lambda / (2 V_r)) = 1.9518e-3 rad, and the app's f_etac from it = 490.51826 Hz | analytic | 1e-9 relative |
| S1.5 effective near range | R_near = 850931 m, T = 37.12e-6 s, reference = window start | R_near,eff = R_near - c T / 4 = 848 148.9 m (c = 299 792 458) | analytic | 1e-6 m |
| S1.6 look angle | H = 785 000 m, R_mid = R_near,eff + (N_r/2) c / (2 f_s) | theta_l = arccos(H / R_mid); closest_approach_range(H, theta_l) = R_mid | analytic | 1e-6 relative |

### S2: Back-projection focuses the real data

Given the ERS-1 dataset as the source, when I add a back-projection node with region `full` and run it as a background job, then it finishes and its image matches the RDA image of the same data.

Validation: `uv run pytest -m slow tests/stages/test_real_data_ers1.py::test_backprojection_matches_rda` (2048 pulses x 256 range columns crop) + manual: run BP full on the canvas and compare with the RDA view.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S2.1 BP focuses | ERS-1 crop, BP full | std/mean of BP magnitude > std/mean of raw magnitude | property | strict inequality |
| S2.2 BP agrees with RDA | ERS-1 crop, BP full and plain RDA | Pearson correlation of the two magnitudes (valid region) >= 0.9 | user | >= 0.9 |

### S3: A dataset round-trips through the standard format

Given a point target simulated by the `raw_data` source and written into the standard `.h5` format with matching metadata, when it is loaded back by the `real_data` source and processed, then the result equals processing the simulated source directly.

Validation: `uv run pytest tests/datasets/ tests/stages/test_real_data.py`

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S3.1 samples and axes | simulated grid written then loaded, reference = pulse centre | samples equal; range and azimuth `AxisState` (rate, first_index, num_time) equal | property | samples within float32 eps, axes exact |
| S3.2 RDA equivalence | same, through plain RDA | final image equals the RDA of the simulated source | property | max abs diff <= 1e-4 x max abs |
| S3.3 window-start reference | same echo delayed by T/2 in the file, reference = window start | the RDA peak lands in the same cell as S3.2 | property | same (row, col) |
| S3.4 BP equivalence | 256 x 256 grid, BP region full, both sources | images equal; peak at the target's expected cell | property | max abs diff <= 1e-4 x max abs; same cell |

### S4: Invalid datasets are rejected with a reason

Given files in the datasets directory, when `GET /datasets` is called, then valid datasets are listed with their metadata and invalid ones are listed as invalid with the reason; a processing request naming an invalid or unknown dataset fails with 422 and that reason.

Validation: `uv run pytest tests/datasets/test_store.py tests/routers/test_datasets.py`

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S4.1 wrong format version | `format = "sar-sim-raw/9"` | invalid, reason names the format version | property | exact match of the reason key |
| S4.2 missing field | no `prf` attribute | invalid, reason names `prf` | property | exact |
| S4.3 shape mismatch | `shape` attr differs from `/samples` | invalid, reason names the shape | property | exact |
| S4.4 checksum | samples altered after writing | invalid, reason names the sha256 | property | exact |
| S4.5 unknown id | request with `dataset = "nope"` | 422, "unknown dataset" | property | exact |

### S5: Target-only features refuse real data

Given a `real_data` source, when the graph has a point-target-analysis node or a back-projection node with region `targets`, then the API answers 422 with a reason, and the canvas palette shows PTA disabled with that reason and new BP nodes default to region `full`.

Validation: `uv run pytest tests/routers/test_processing_real_data.py` + `pnpm test` (graph rules) + manual: pick ERS-1 on the canvas, check the palette.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S5.1 PTA | real_data -> RDA -> pta | 422, "point-target analysis needs simulated targets" | property | exact |
| S5.2 BP targets | real_data -> backprojection(region=targets) | 422, reason names region targets | property | exact |
| S5.3 palette | web graph rules with a real source | PTA disabled with the reason; BP default region `full` | property | exact |

### S6: Picking a dataset fills the scenario and locks the acquisition fields

Given the Processing canvas with a simulated scenario, when I pick the ERS-1 source, then the scenario takes the dataset's values, PRF, f_s and near range are locked with a "from dataset ERS-1" badge, V_r, chirp sign, f_dc (squint), lambda and L_a stay editable, and picking Simulated again restores the previous scenario.

Validation: `pnpm test` (pure module that maps dataset metadata to a scenario and back) + manual: pick ERS-1, edit V_r by 2 % and see the defocus, switch back to Simulated.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S6.1 mapping | ERS-1 metadata | prf 1679.902, f_s 18.962468e6, T 37.12e-6, K = +15.5083e6/37.12e-6, f_0 = c/0.056666, V 7120.7327, L_a 12, squint 1.9518e-3 rad, H 785e3 | user (data note) | 1e-9 relative |
| S6.2 locks | ERS-1 source active | prf, sampling_rate locked; velocity, chirp sign, squint, carrier, antenna length editable | user | exact |
| S6.3 restore | pick ERS-1 then Simulated | scenario equals the one before | property | deep equal |
