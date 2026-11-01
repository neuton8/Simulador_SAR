"""Out-of-core helpers of a background job: chunk spans, corner turn and the chunk runner."""

import threading
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any, Literal

import numpy as np

from sar_sim.core.blocks import ProcessingData
from sar_sim.primitives.processing.transforms import FFT_WORKERS

# Working set of a chunk, in copies of its complex64 input (input, padded output, temporaries).
CHUNK_OVERHEAD = 12
TILE_SIDE = 2048  # corner-turn tile (32 MiB complex64)


def chunk_spans(total: int, line_samples: int, budget_bytes: int) -> list[tuple[int, int]]:
    """Split ``total`` lines into half-open spans of at most
    ``max(1, budget_bytes // (CHUNK_OVERHEAD * 8 * line_samples))`` lines.

    Parameters
    ----------
    total : int
        Lines (rows or columns) to cover, >= 1.
    line_samples : int
        Samples of one line, >= 1.
    budget_bytes : int
        Memory one chunk may use, in bytes.

    Returns
    -------
    list of tuple of int
        Consecutive ``(start, stop)`` spans covering ``[0, total)``.

    Raises
    ------
    ValueError
        If ``total`` or ``line_samples`` is < 1.
    """
    if total < 1 or line_samples < 1:
        raise ValueError(f"total and line_samples must be >= 1, got {total} and {line_samples}.")
    lines = max(1, budget_bytes // (CHUNK_OVERHEAD * 8 * line_samples))
    return [(start, min(start + lines, total)) for start in range(0, total, lines)]


def turned_copy(source: np.ndarray, path: Path, fortran_order: bool) -> np.memmap:
    """Copy a 2D complex64 matrix into a new ``.npy`` memmap of the given order, tile by tile
    (``TILE_SIDE`` squared), so both files are read and written in contiguous runs.

    Parameters
    ----------
    source : numpy.ndarray
        The matrix (a memmap in the other order, usually).
    path : pathlib.Path
        New ``.npy`` file; its folder must exist.
    fortran_order : bool
        Order of the copy: True for column-major, False for row-major.

    Returns
    -------
    numpy.memmap
        The copy, opened read-only.
    """
    rows, cols = source.shape
    out = np.lib.format.open_memmap(
        path, mode="w+", dtype=np.complex64, shape=(rows, cols), fortran_order=fortran_order
    )
    for r0 in range(0, rows, TILE_SIDE):
        for c0 in range(0, cols, TILE_SIDE):
            out[r0 : r0 + TILE_SIDE, c0 : c0 + TILE_SIDE] = source[
                r0 : r0 + TILE_SIDE, c0 : c0 + TILE_SIDE
            ]
    out.flush()
    del out
    return np.lib.format.open_memmap(path, mode="r")


def run_chunked(
    function: Callable[..., ProcessingData],
    kwargs: Mapping[str, Any],
    source: ProcessingData | None,
    axis: Literal["rows", "columns"],
    spans: Sequence[tuple[int, int]],
    open_output: Callable[[tuple[int, int], bool], np.memmap],
    threads: int,
    on_progress: Callable[[float], None],
) -> ProcessingData:
    """Run a block chunk by chunk into a memmap and return the whole result (memmap-backed).

    ``source`` is the input (a memmap in the order of ``axis``: C for rows, Fortran for
    columns), or None for a source block, which gets ``output_rows=span`` in its kwargs.
    The first span runs alone; its result's axes give the output shape
    ``(azimuth.length, range.length)``; ``open_output(shape, axis == "columns")`` creates it.
    The other spans run in a ``ThreadPoolExecutor(threads)``; each task sets
    ``FFT_WORKERS`` to 1, copies its input slice into memory
    (``ProcessingData(np.array(slice), source axes, row_offset or col_offset = span start)``),
    calls ``function`` and writes the result slice. ``on_progress(done / len(spans))`` is
    called after every span (from the worker threads; the caller throttles).

    Raises
    ------
    ValueError
        Whatever the block raises, or a chunk result whose size along ``axis`` differs from
        its span or whose other size differs from the first chunk's.
    """
    by_rows = axis == "rows"
    lock = threading.Lock()
    done = 0
    output: np.ndarray | None = None

    def compute(span: tuple[int, int]) -> ProcessingData:
        start, stop = span
        if source is None:
            return function(**{**kwargs, "output_rows": span})
        piece = source.data[start:stop] if by_rows else source.data[:, start:stop]
        offsets = {"row_offset": start} if by_rows else {"col_offset": start}
        chunk = replace(source, data=np.array(piece), **offsets)
        return function(chunk, **kwargs)

    def write(span: tuple[int, int], result: ProcessingData) -> None:
        nonlocal done
        start, stop = span
        assert output is not None
        expected = (stop - start, output.shape[1]) if by_rows else (output.shape[0], stop - start)
        if result.data.shape != expected:
            raise ValueError(
                f"The chunk {start}:{stop} of the {axis} gave a {result.data.shape} result, "
                f"expected {expected}."
            )
        if by_rows:
            output[start:stop] = result.data
        else:
            output[:, start:stop] = result.data
        with lock:  # one call at a time, so the reported fractions never go backwards
            done += 1
            on_progress(done / len(spans))

    def task(span: tuple[int, int]) -> None:
        token = FFT_WORKERS.set(1)
        try:
            write(span, compute(span))
        finally:
            FFT_WORKERS.reset(token)

    first = compute(spans[0])
    shape = (first.azimuth.length, first.range.length)
    output = open_output(shape, not by_rows)
    write(spans[0], first)
    whole = replace(first, data=output, row_offset=0, col_offset=0)
    del first  # free the first chunk while the others run
    if len(spans) > 1:
        pool = ThreadPoolExecutor(max_workers=max(1, threads))
        try:
            futures = [pool.submit(task, span) for span in spans[1:]]
            for future in futures:
                future.result()
        except BaseException:
            pool.shutdown(wait=True, cancel_futures=True)
            raise
        pool.shutdown()
    return whole
