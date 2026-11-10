---
name: primitive-function
description: Use when adding a new primitive, stage or pipeline function to api/src/sar_sim/, or when writing/generating its paired pytest file. Applies the project's validate-first + NumPy docstring + declared-LaTeX-equation + mirrored-pytest convention for the atomic SAR simulator design.
---

# Primitive Function

## Overview

The backend is atomic: **primitives** (one pure function, one equation) -> **stages** (compositions of primitives) -> **pipelines** (ordered stages = an algorithm). Every primitive declares its LaTeX equation and symbol legend next to the function, so the frontend can show it behind a "?" button. Every primitive has a mirrored pytest file. Source of truth: `docs/SPEC.md`.

## Prerequisite check

Before writing anything, confirm `api/src/sar_sim/core/registry.py` exists and defines `primitive` and `Param`. If it does not, STOP and tell the user: the registry must be planned and created first. Do not invent it.

## Function pattern

- Location: `api/src/sar_sim/primitives/<group>/<module>.py`, `<group>` in `signal | geometry | echo | processing | quality`. One primitive per function; a module may hold a few closely related ones.
- Decorate with `@primitive(...)`:

```python
@primitive(
    name="chirp",
    group="signal",
    equation=r"s(t) = \mathrm{rect}\!\left(\frac{t}{T_p}\right)\exp\!\left(j\pi K t^{2}\right)",
    symbols={"t": "fast time (s)", "T_p": "pulse duration (s)", "K": "chirp rate (Hz/s)"},
    params=[Param("pulse_duration", unit="s", symbol="T"), Param("chirp_rate", unit="Hz/s", symbol="K")],
)
def chirp(t: np.ndarray, pulse_duration: float, chirp_rate: float) -> np.ndarray:
```

- The equation is raw LaTeX, concise, and is the exact math the code implements. Every symbol in it appears in `symbols` with its unit. Every function argument that the user can set appears in `params`.
- SI units everywhere (Hz, s, m, m/s). Say the unit in the docstring.
- Pure function: no I/O, no globals, no randomness unless a `seed` argument is passed.
- Coerce array-like arguments up front: `t = np.asarray(t, dtype=float)`.
- **All validation before any computation**, each check its own `if`, raising `ValueError` with an f-string that includes the offending value:

```python
if pulse_duration <= 0:
    raise ValueError(f"pulse_duration must be > 0, got {pulse_duration}.")
```

- NumPy docstring: summary line, optional formula/rationale paragraph, `Parameters` (`name : type`, shape for arrays, unit, default for kwargs), `Returns` (shape, dtype), `Raises`.
- Return the natural shape (ndarray / tuple / scalar). Several related named outputs: a frozen dataclass defined next to the function (one field per output, its unit in a trailing comment), never a dict. One entry per item (e.g. per target) is a tuple of a smaller frozen dataclass; a value that can be absent is `float | None`, not NaN. An API model that copies such a result field for field reads it with `Model.model_validate(obj, from_attributes=True)` (pydantic turns an ndarray into `list[float]`), with a test that the model's fields are fields of the dataclass; a router that transforms values (dB, real/imag) maps them explicitly. Examples: `RawDataGrid`, `TargetIllumination` and `RawData` in `stages/raw_data.py`; `SceneGeometry` in `stages/scene_geometry.py`. `tests/stages/test_stage_results.py` checks that every registered stage returns a frozen dataclass.
- Stages and pipelines are declarative compositions in `stages/` and `pipelines/`; they contain no math of their own.

## Test pattern

- File: `api/tests/primitives/<group>/test_<module>.py` (same mirroring for `stages/`). Imports are package imports: `from sar_sim.primitives.signal.chirp import chirp`.
- One `TestX` class per function, `X` = PascalCase of the function name.
- Always include: output shape and dtype; one analytic value computed by hand from the declared equation (state the hand calculation in a comment); a metadata test asserting `equation`, `symbols` and `params` are declared and that every non-empty `Param.symbol` is a key of `symbols`.
- Add edge cases specific to the function (boundaries, zero, odd/even lengths).
- Only test `ValueError` paths that exist. Group them in a shared `TestValidation` class, one method per bad input.
- Reusable synthetic-data builders go at module scope.
- Do not use random data without a fixed seed.

## Equation model

Every primitive a stage uses must be a node of the equation model (`api/src/sar_sim/model/`), or `tests/model/test_coverage.py` fails. When you add one:

1. Add a `primitive_node(...)` to `NODES` in `model/nodes.py`: a lane, the next free `order` in it, a plain-text title (letters, digits, spaces, hyphens), a one-sentence role, and `branch`/`notes` when they apply. A primitive gets more than one node only when the data path passes through it twice (the FFT and IFFT): one node per block, each with `node_id=` and `stage=`.
2. Add its incoming and outgoing `Edge`s. An edge means the target's equation uses the quantity the source produces; `quantity` is its LaTeX symbol. Tag the node with a `branch` when it exists for one option only; tag the edge instead (`branches=(TAG,)`) when its endpoints serve every option but this dataflow exists for one (e.g. a window into the matched filter); give several tags when it needs several options at once (all must be active).
3. Add the node id to a chapter in `model/chapters.py`. A node of a processing block's stage joins that block's generated chapter by itself; a new block in a pipeline needs a `BLOCK_STORIES` entry.
4. Pass `reference=` to `@primitive` when a source equation is cited.
5. Regenerate `docs/MODEL.md` with `cd api && uv run python -m sar_sim.model.docs`.

Do not add review entries; the user sets them during audits.

## Checklist

1. Check the registry exists (see Prerequisite check).
2. Write the function: asarray, validations first, NumPy docstring, `@primitive` metadata.
3. Write `api/tests/.../test_<module>.py` as above.
4. Place the primitive in the equation model (see Equation model) and regenerate docs/MODEL.md.
5. Run `cd api && uv run pytest tests/<path> -v` and `uv run ruff check src tests`; report results. Never use bare `python` or `pytest`.
6. Do not commit per function. When the whole task is done, post the `git add` / `git commit` commands following the `conventional-commits` skill. Never run `git add`, `git commit` or `git push`; the user runs them. Never add co-author trailers.
