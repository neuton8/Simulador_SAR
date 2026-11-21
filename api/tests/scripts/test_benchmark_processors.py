"""Properties of the processor benchmark script.

Plan docs/changes/processor-benchmark/plan.md, cases C1–C7.
"""

import copy
import importlib.util
import socket
import sys
from pathlib import Path

import pytest

from sar_sim.pipelines.rda import RDA_BLOCKS, RDA_TIME_BLOCKS
from sar_sim.schemas.raw_data import RawDataParams, scenario_groups
from sar_sim.stages.raw_data import raw_data_grid

_spec = importlib.util.spec_from_file_location(
    "benchmark_processors",
    Path(__file__).resolve().parents[2] / "scripts" / "benchmark_processors.py",
)
assert _spec is not None and _spec.loader is not None
bp = importlib.util.module_from_spec(_spec)
sys.modules["benchmark_processors"] = bp
_spec.loader.exec_module(bp)

TINY = copy.deepcopy(bp.DEFAULT_SCENARIO)
TINY["antenna"]["antenna_length"] = 8.0
TINY["chirp"]["pulse_duration"] = 2e-6
TINY["chirp"]["chirp_rate"] = 50e12
TINY["platform"]["squint"] = 0.0


@pytest.fixture(scope="module")
def samples_once():
    """Run the benchmark once per module; samples() raises in the test body, not in setup."""
    cache: list = []

    def get():
        if not cache:
            cache.extend(
                bp.benchmark(TINY, (64, 128), 1, include_default=True, log=lambda _m: None)
            )
        return cache

    return get


def _groups(samples):
    """Group samples by (case, repeat, processor), keeping sample order."""
    out: dict[tuple[str, int, str], list] = {}
    for s in samples:
        out.setdefault((s.case, s.repeat, s.processor), []).append(s)
    return out


@pytest.mark.slow
def test_pulse_counts(samples_once):
    samples = samples_once()
    by_case = {s.case: s.num_pulses for s in samples}
    assert by_case["64"] == 64
    assert by_case["128"] == 128
    grid = raw_data_grid(**scenario_groups(RawDataParams.model_validate(TINY)))
    assert {s.num_pulses for s in samples if s.case == "default"} == {grid.num_pulses}


@pytest.mark.slow
def test_processor_total_is_sum_of_blocks(samples_once):
    samples = samples_once()
    for (_case, _rep, proc), group in _groups(samples).items():
        if proc == "raw_data":
            continue
        blocks = [s for s in group if s.block != "total"]
        totals = [s for s in group if s.block == "total"]
        assert len(totals) == 1
        assert all(s.block != "raw_data" for s in blocks)
        assert totals[0].seconds == pytest.approx(sum(s.seconds for s in blocks), rel=1e-12)


@pytest.mark.slow
def test_block_sets(samples_once):
    samples = samples_once()
    expected = {
        "rda": tuple(RDA_BLOCKS),
        "rda_time": tuple(RDA_TIME_BLOCKS),
        "bp_targets": ("range_correlation", "backprojection"),
        "bp_full": ("range_correlation", "backprojection"),
    }
    for (_case, _rep, proc), group in _groups(samples).items():
        blocks = tuple(s.block for s in group if s.block != "total")
        if proc == "raw_data":
            assert blocks == ("raw_data",)
        else:
            assert blocks == expected[proc]
    assert all(s.seconds > 0 for s in samples)


@pytest.mark.slow
def test_backprojection_pixels(samples_once):
    samples = samples_once()
    for s in samples:
        if s.block == "total":
            continue
        if s.block == "backprojection" and s.processor == "bp_full":
            assert s.pixels_summed == s.num_pulses * s.num_samples
        elif s.block == "backprojection" and s.processor == "bp_targets":
            assert s.pixels_summed is not None
            assert 0 < s.pixels_summed <= 128**2
        else:
            assert s.pixels_summed is None


def test_median():
    assert bp.median([3.0, 1.0, 2.0]) == 2.0
    assert bp.median([4.0, 1.0, 3.0, 2.0]) == 2.5


@pytest.mark.slow
def test_markdown_has_host_cpu_and_rows(samples_once):
    samples = samples_once()
    text = bp.render_markdown(samples, bp.machine_info(), repeats=1)
    assert socket.gethostname() in text
    assert bp.cpu_name() in text
    rows = [
        line for line in text.splitlines() if line.startswith("| ") and not line.startswith("| ---")
    ]
    assert len(rows) - 1 == 3  # minus the header line


def test_parse_args():
    quick = bp.parse_args(["--quick"])
    assert quick.pulse_counts == (256, 512)
    assert quick.repeats == 1
    assert quick.include_default is False
    assert quick.csv_path == bp.ROOT / "tmp/benchmarks/processors-quick.csv"
    assert quick.md_path is None
    full = bp.parse_args([])
    assert full.pulse_counts == (256, 512, 1024, 2048, 4096)
    assert full.repeats == 3
    assert full.include_default is True
    assert full.csv_path == bp.ROOT / "docs/benchmarks/processors.csv"
    assert full.md_path == bp.ROOT / "docs/benchmarks/processors.md"
