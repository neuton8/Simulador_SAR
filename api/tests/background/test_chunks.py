import threading

import numpy as np
import pytest

from sar_sim.background.chunks import CHUNK_OVERHEAD, chunk_spans, run_chunked, turned_copy
from sar_sim.core.blocks import AxisState, ProcessingData
from sar_sim.stages.raw_data import raw_data_source
from sar_sim.stages.transforms import azimuth_fft, range_fft

AIRCRAFT = dict(
    altitude=10e3,
    look_angle=1.230457,
    squint=0.01745329,
    velocity=250.0,
    carrier_frequency=9.4e9,
    antenna_length=1.0,
    antenna_height=0.24,
    prf=600.0,
    pulse_duration=10e-6,
    chirp_rate=10e12,
    sampling_rate=120e6,
    targets=[(0.0, 0.0, 1.0)],
)


def _matrix(rows, cols, seed=0):
    rng = np.random.default_rng(seed)
    return (rng.standard_normal((rows, cols)) + 1j * rng.standard_normal((rows, cols))).astype(
        np.complex64
    )


def _source(rows=64, cols=40):
    return ProcessingData(
        _matrix(rows, cols),
        AxisState("time", 600.0, 0, rows, rows),
        AxisState("time", 120e6, 0, cols, cols),
    )


def _saved(disk_tmp, data, fortran):
    """``data`` stored as a read-only memmap in the given order."""
    path = disk_tmp / ("f.npy" if fortran else "c.npy")
    np.save(path, np.asfortranarray(data.data) if fortran else data.data)
    return ProcessingData(np.load(path, mmap_mode="r"), data.azimuth, data.range)


class _Output:
    """``open_output`` that records the shape and order it was asked for."""

    def __init__(self, folder):
        self.folder = folder
        self.calls = []

    def __call__(self, shape, fortran_order):
        self.calls.append((shape, fortran_order))
        return np.lib.format.open_memmap(
            self.folder / "out.npy",
            mode="w+",
            dtype=np.complex64,
            shape=shape,
            fortran_order=fortran_order,
        )


class TestChunkSpans:
    def test_budget_sets_the_lines_per_span(self):
        assert chunk_spans(10, 100, CHUNK_OVERHEAD * 8 * 100 * 3) == [
            (0, 3),
            (3, 6),
            (6, 9),
            (9, 10),
        ]

    def test_budget_below_one_line_gives_single_line_spans(self):
        assert chunk_spans(3, 100, 1) == [(0, 1), (1, 2), (2, 3)]

    def test_one_span_when_everything_fits(self):
        assert chunk_spans(10, 100, 2**30) == [(0, 10)]

    def test_empty_input_raises(self):
        with pytest.raises(ValueError, match="must be >= 1"):
            chunk_spans(0, 100, 2**20)


@pytest.mark.slow
class TestTurnedCopy:
    @pytest.mark.parametrize("fortran", [True, False])
    def test_copy_equals_the_source_in_the_requested_order(self, disk_tmp, fortran):
        source = _matrix(5000, 3000)  # crosses the tile edges
        np.save(disk_tmp / "source.npy", np.asfortranarray(source) if not fortran else source)
        mapped = np.load(disk_tmp / "source.npy", mmap_mode="r")
        turned = turned_copy(mapped, disk_tmp / "turned.npy", fortran_order=fortran)
        assert turned.flags.f_contiguous == fortran
        assert turned.flags.c_contiguous == (not fortran)
        assert not turned.flags.writeable
        np.testing.assert_array_equal(turned, source)


class TestRunChunked:
    def test_rows_equal_the_whole_run_and_are_c_ordered(self, disk_tmp):
        source = _saved(disk_tmp, _source(70, 40), fortran=False)
        out = _Output(disk_tmp)
        progress = []
        result = run_chunked(
            range_fft, {}, source, "rows", chunk_spans(70, 1, 8 * 10 * 12), out, 3, progress.append
        )
        whole = range_fft(source)
        np.testing.assert_allclose(result.data, whole.data, rtol=1e-5, atol=1e-5)
        assert result.data.flags.c_contiguous
        assert out.calls == [(whole.data.shape, False)]
        assert result.azimuth == whole.azimuth
        assert result.range == whole.range
        assert (result.row_offset, result.col_offset) == (0, 0)
        assert len(progress) == 7
        assert progress[-1] == 1.0
        assert progress == sorted(progress)

    def test_columns_equal_the_whole_run_and_are_fortran_ordered(self, disk_tmp):
        data = _source(64, 70)
        source = _saved(disk_tmp, data, fortran=True)
        out = _Output(disk_tmp)
        result = run_chunked(
            azimuth_fft,
            {"squint": 0.0, "velocity": 250.0, "carrier_frequency": 9.4e9},
            source,
            "columns",
            chunk_spans(70, 1, 8 * 10 * 12),
            out,
            3,
            lambda fraction: None,
        )
        whole = azimuth_fft(data, 0.0, 250.0, 9.4e9)
        np.testing.assert_allclose(result.data, whole.data, rtol=1e-5, atol=1e-5)
        assert result.data.flags.f_contiguous
        assert out.calls == [(whole.data.shape, True)]

    @pytest.mark.slow
    def test_source_block_runs_on_output_rows(self, disk_tmp):
        out = _Output(disk_tmp)
        progress = []
        result = run_chunked(
            raw_data_source,
            AIRCRAFT,
            None,
            "rows",
            [(0, 1500), (1500, 3000), (3000, 4591)],
            out,
            2,
            progress.append,
        )
        whole = raw_data_source(**AIRCRAFT)
        peak = float(np.abs(whole.data).max())
        np.testing.assert_allclose(result.data, whole.data, rtol=1e-5, atol=1e-6 * peak)
        assert progress[-1] == 1.0
        assert len(progress) == 3

    def test_single_span_needs_no_pool(self, disk_tmp):
        source = _saved(disk_tmp, _source(), fortran=False)
        result = run_chunked(
            range_fft, {}, source, "rows", [(0, 64)], _Output(disk_tmp), 4, lambda f: None
        )
        np.testing.assert_allclose(result.data, range_fft(source).data, rtol=1e-5, atol=1e-5)

    def test_chunks_run_with_one_fft_worker(self, disk_tmp):
        from sar_sim.primitives.processing.transforms import FFT_WORKERS

        seen = []

        def spy(chunk):
            seen.append((threading.current_thread() is threading.main_thread(), FFT_WORKERS.get()))
            return chunk

        source = _saved(disk_tmp, _source(), fortran=False)
        run_chunked(
            spy, {}, source, "rows", [(0, 32), (32, 64)], _Output(disk_tmp), 2, lambda f: None
        )
        assert seen == [(True, -1), (False, 1)]

    def test_block_error_propagates(self, disk_tmp):
        def boom(chunk):
            if chunk.row_offset == 20:
                raise ValueError("boom in the third span")
            return chunk

        source = _saved(disk_tmp, _source(30, 8), fortran=False)
        spans = [(0, 10), (10, 20), (20, 30)]
        with pytest.raises(ValueError, match="boom in the third span"):
            run_chunked(boom, {}, source, "rows", spans, _Output(disk_tmp), 2, lambda f: None)

    def test_wrong_chunk_size_is_an_error(self, disk_tmp):
        def drop_a_row(chunk):
            return ProcessingData(chunk.data[:-1], chunk.azimuth, chunk.range)

        source = _saved(disk_tmp, _source(30, 8), fortran=False)
        with pytest.raises(ValueError, match="expected"):
            run_chunked(
                drop_a_row,
                {},
                source,
                "rows",
                [(0, 10), (10, 30)],
                _Output(disk_tmp),
                1,
                lambda f: None,
            )
