"""Benchmark the SAR processors: RDA, Time-domain RDA and back-projection.

Times four processors (RDA, Time-domain RDA, BP with ``region = targets`` and BP with
``region = full``) as the sum of their block times (Raw data excluded; it has its own column) on
the default scene and on 256 to 4096 pulses (manual flight centred on the aperture). Every run
computes in full: new caches per repeat, median over the repeats, no extrapolation.

Run::

    cd api && uv run python scripts/benchmark_processors.py [--quick]

Outputs: ``docs/benchmarks/processors.csv`` (long format) and ``docs/benchmarks/processors.md``
(host, CPU, medians, BP us/px). ``--quick`` runs 256 and 512 pulses once, prints the table and
writes only ``tmp/benchmarks/processors-quick.csv``.
"""

from __future__ import annotations

import argparse
import copy
import csv
import gc
import platform
import socket
import statistics
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from sar_sim.core.cache import STAGE_CACHE, LruCache
from sar_sim.core.catalog import load_catalog
from sar_sim.core.graph import evaluate
from sar_sim.core.machine import read_machine
from sar_sim.pipelines.backprojection import BACKPROJECTION
from sar_sim.pipelines.rda import RDA_BLOCKS, RDA_TIME_BLOCKS
from sar_sim.primitives.echo.antenna import _array_main_lobe
from sar_sim.schemas.processing import ProcessingRequest, graph_order
from sar_sim.schemas.raw_data import RawDataParams, scenario_groups
from sar_sim.stages.raw_data import MAX_PRESUM_INPUT_SAMPLES, raw_data_grid

ROOT = Path(__file__).resolve().parents[2]
PULSE_COUNTS: tuple[int, ...] = (256, 512, 1024, 2048, 4096)
QUICK_PULSE_COUNTS: tuple[int, ...] = (256, 512)
REPEATS = 3
DEFAULT_SCENARIO: dict[str, Any] = {  # handout Table 2, nested RawDataParams body
    "platform": {
        "altitude": 10e3,
        "look_angle": 1.230457,
        "squint": 0.01745329,
        "velocity": 250.0,
        "prf": 600.0,
    },
    "antenna": {
        "carrier_frequency": 9.4e9,
        "antenna_length": 1.0,
        "antenna_height": 0.24,
        "beam_pattern": "sinc2",
    },
    "chirp": {"pulse_duration": 10e-6, "chirp_rate": 10e12, "sampling_rate": 120e6},
    "targets": [{"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0}],
}
PROCESSORS: dict[str, tuple[str, ...]] = {
    "rda": tuple(RDA_BLOCKS),
    "rda_time": tuple(RDA_TIME_BLOCKS),
    "bp_targets": tuple(BACKPROJECTION.blocks),
    "bp_full": tuple(BACKPROJECTION.blocks),
}
PROCESSOR_LABELS = {
    "raw_data": "Raw data",
    "rda": "RDA",
    "rda_time": "Time-domain RDA",
    "bp_targets": "BP targets",
    "bp_full": "BP full",
}


@dataclass(frozen=True)
class Sample:
    """One timed block call (or a processor total)."""

    case: str  # "default" or the requested pulse count, e.g. "256"
    num_pulses: int  # actual N_a of the raw grid
    num_samples: int  # actual N_r of the raw grid
    repeat: int  # 0-based
    processor: str  # "raw_data" or a PROCESSORS key
    block: str  # block name, or "total" for a processor's sum
    seconds: float
    pixels_summed: int | None


@dataclass(frozen=True)
class Options:
    """Parsed command line."""

    pulse_counts: tuple[int, ...]
    repeats: int
    include_default: bool
    csv_path: Path
    md_path: Path | None


def _stderr(msg: str) -> None:
    """Print a progress line to stderr."""
    print(msg, file=sys.stderr)


def median(values: Sequence[float]) -> float:
    """Return the median of ``values`` as a float.

    Raises
    ------
    ValueError
        If ``values`` is empty.
    """
    if len(values) == 0:
        raise ValueError("median of an empty sequence.")
    return float(statistics.median(values))


def with_pulses(base: Mapping[str, Any], num_pulses: int) -> dict[str, Any]:
    """Return a deep copy of ``base`` with a manual flight recording exactly ``num_pulses``.

    The flight is centred on the Auto aperture: with ``dx = velocity / prf``,
    ``n_c = round((auto_flight_start + auto_flight_stop) / 2 / dx)`` and ``n0 = n_c - n // 2``,
    ``flight = {"start": (n0 - 0.5) * dx, "stop": (n0 + n - 0.5) * dx}``.

    Raises
    ------
    ValueError
        If ``num_pulses < 2``.
    """
    if num_pulses < 2:
        raise ValueError(f"num_pulses must be >= 2, got {num_pulses}.")
    body = copy.deepcopy(dict(base))
    grid = raw_data_grid(**scenario_groups(RawDataParams.model_validate(body)))
    dx = body["platform"]["velocity"] / body["platform"]["prf"]
    n_c = round((grid.auto_flight_start + grid.auto_flight_stop) / 2 / dx)
    n0 = n_c - num_pulses // 2
    body["flight"] = {"start": (n0 - 0.5) * dx, "stop": (n0 + num_pulses - 0.5) * dx}
    return body


def chain(processor: str) -> list[dict[str, Any]]:
    """Return the node list Raw data -> the blocks of ``processor``, default params."""
    nodes: list[dict[str, Any]] = [{"id": "raw", "block": "raw_data"}]
    previous = "raw"
    for block in PROCESSORS[processor]:
        node: dict[str, Any] = {"id": block, "block": block, "input": previous}
        if block == "backprojection":
            node["region"] = "full" if processor == "bp_full" else "targets"
        nodes.append(node)
        previous = block
    return nodes


def _new_cache() -> LruCache:
    """A result cache big enough for one benchmark run."""
    return LruCache(
        64, max(2**30, read_machine().total_ram // 2), lambda d: getattr(d, "nbytes", 0)
    )


def run_case(case: str, body: Mapping[str, Any], repeat: int) -> list[Sample]:
    """Time Raw data and every processor once on ``body``.

    Each processor runs in a new ``LruCache`` seeded only with the Raw data result, through
    ``evaluate(..., timings={}, fresh=True)``. One sample per non-raw block plus a ``"total"``
    sample (their sum, Raw data excluded).
    """
    _array_main_lobe.cache_clear()
    STAGE_CACHE.clear()
    gc.collect()
    load_catalog()
    plans = {}
    for name in PROCESSORS:
        request = ProcessingRequest.model_validate({"scenario": body, "nodes": chain(name)})
        order, keys = graph_order(request)
        plans[name] = (order, {n.id: n for n in order}, keys, request)
    first = next(iter(plans.values()))
    engine = scenario_groups(first[3].scenario) | {
        "sample_limit": 2**26,
        "presum_input_limit": MAX_PRESUM_INPUT_SAMPLES,
        "output_rows": None,
    }
    raw_key = first[2]["raw"]
    assert all(plan[2]["raw"] == raw_key for plan in plans.values())

    raw_timings: dict[str, Any] = {}
    raw = evaluate("raw", first[1], first[2], engine, _new_cache(), timings=raw_timings)
    num_pulses, num_samples = raw.data.shape
    out = [
        Sample(
            case,
            num_pulses,
            num_samples,
            repeat,
            "raw_data",
            "raw_data",
            raw_timings[raw_key].seconds,
            None,
        )
    ]
    for name, (order, by_id, keys, _request) in plans.items():
        cache = _new_cache()
        cache.put(raw_key, raw)
        timings: dict[str, Any] = {}
        evaluate(order[-1].id, by_id, keys, engine, cache, timings=timings, fresh=True)
        total = 0.0
        for node in order:
            if keys[node.id] == raw_key:
                continue
            t = timings[keys[node.id]]
            total += t.seconds
            out.append(
                Sample(
                    case,
                    num_pulses,
                    num_samples,
                    repeat,
                    name,
                    node.block,
                    t.seconds,
                    t.pixels_summed,
                )
            )
        out.append(Sample(case, num_pulses, num_samples, repeat, name, "total", total, None))
        del cache, timings
        gc.collect()
    return out


def benchmark(
    base: Mapping[str, Any],
    pulse_counts: Sequence[int],
    repeats: int,
    *,
    include_default: bool = True,
    csv_path: Path | None = None,
    log: Callable[[str], None] = _stderr,
) -> list[Sample]:
    """Run every case ``repeats`` times and return all samples.

    Cases are the default scene (if ``include_default``) then each pulse count via
    ``with_pulses``; loops case-outer, repeat-inner; logs one line per case and repeat; rewrites
    the CSV after every case when ``csv_path`` is set.
    """
    cases: list[tuple[str, dict[str, Any]]] = []
    if include_default:
        cases.append(("default", dict(base)))
    cases.extend((str(n), with_pulses(base, n)) for n in pulse_counts)
    samples: list[Sample] = []
    for k, (case, body) in enumerate(cases, start=1):
        for repeat in range(repeats):
            run = run_case(case, body, repeat)
            samples.extend(run)
            totals = ", ".join(
                f"{s.processor} {s.seconds:.2f} s"
                for s in run
                if s.block == "total" or s.processor == "raw_data"
            )
            log(
                f"[{k}/{len(cases)}] case {case} ({run[0].num_pulses} × {run[0].num_samples}), "
                f"repeat {repeat + 1}/{repeats}: {totals}"
            )
        if csv_path is not None:
            write_csv(samples, csv_path)
    return samples


def write_csv(samples: Sequence[Sample], path: Path) -> None:
    """Write ``samples`` as long-format CSV to ``path`` (empty cell for None)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "case",
                "num_pulses",
                "num_samples",
                "repeat",
                "processor",
                "block",
                "seconds",
                "pixels_summed",
            ]
        )
        for s in samples:
            w.writerow(
                [
                    s.case,
                    s.num_pulses,
                    s.num_samples,
                    s.repeat,
                    s.processor,
                    s.block,
                    repr(s.seconds),
                    "" if s.pixels_summed is None else s.pixels_summed,
                ]
            )


def cpu_name() -> str:
    """Return the CPU model name (``/proc/cpuinfo``, else ``platform.processor()``)."""
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name") and ":" in line:
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def machine_info() -> dict[str, str]:
    """Return host, CPU, cores, RAM, Python, NumPy and UTC date as strings."""
    machine = read_machine()
    return {
        "host": socket.gethostname(),
        "cpu": cpu_name(),
        "cores": str(machine.physical_cores),
        "ram": f"{machine.total_ram / 2**30:.1f} GiB",
        "python": platform.python_version(),
        "numpy": np.__version__,
        "date": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
    }


def render_markdown(samples: Sequence[Sample], info: Mapping[str, str], repeats: int) -> str:
    """Render the results as the ``processors.md`` Markdown report."""

    def totals(case: str, processor: str) -> float:
        block = "raw_data" if processor == "raw_data" else "total"
        return median(
            [
                s.seconds
                for s in samples
                if s.case == case and s.processor == processor and s.block == block
            ]
        )

    def per_pixel(case: str, processor: str) -> float:
        return median(
            [
                s.seconds / s.pixels_summed * 1e6
                for s in samples
                if s.case == case
                and s.processor == processor
                and s.block == "backprojection"
                and s.pixels_summed
            ]
        )

    shape: dict[str, tuple[int, int]] = {}
    for s in samples:
        shape.setdefault(s.case, (s.num_pulses, s.num_samples))
    lines = [
        "# Processor benchmark",
        "",
        f"Host {info['host']}, CPU {info['cpu']}, {info['cores']} physical cores, "
        f"{info['ram']} RAM, Python {info['python']}, NumPy {info['numpy']}, {info['date']}.",
        "",
        f"Median of {repeats} repeat(s); every run computed in full (no extrapolation); times "
        "are block calls only (core/graph.py evaluate); processor time excludes Raw data.",
        "",
        "Command: `cd api && uv run python scripts/benchmark_processors.py`",
        "",
        "| N_a | N_r | Raw data (s) | RDA (s) | Time-domain RDA (s) | BP targets (s) "
        "| BP targets (µs/px) | BP full (s) | BP full (µs/px) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for case in sorted(shape, key=lambda c: shape[c][0]):
        n_a, n_r = shape[case]
        label = f"{n_a} (default)" if case == "default" else str(n_a)
        lines.append(
            f"| {label} | {n_r} | {totals(case, 'raw_data'):.3f} | {totals(case, 'rda'):.3f} "
            f"| {totals(case, 'rda_time'):.3f} | {totals(case, 'bp_targets'):.3f} "
            f"| {per_pixel(case, 'bp_targets'):.1f} | {totals(case, 'bp_full'):.3f} "
            f"| {per_pixel(case, 'bp_full'):.1f} |"
        )
    lines += ["", "CSV: docs/benchmarks/processors.csv", ""]
    return "\n".join(lines)


def parse_args(argv: Sequence[str] | None = None) -> Options:
    """Parse the command line (only ``--quick``) into ``Options``."""
    parser = argparse.ArgumentParser(description="Benchmark the SAR processors.")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="256 and 512 pulses, 1 repeat, no default row; writes only tmp/benchmarks.",
    )
    args = parser.parse_args(argv)
    if args.quick:
        return Options(
            QUICK_PULSE_COUNTS, 1, False, ROOT / "tmp/benchmarks/processors-quick.csv", None
        )
    return Options(
        PULSE_COUNTS,
        REPEATS,
        True,
        ROOT / "docs/benchmarks/processors.csv",
        ROOT / "docs/benchmarks/processors.md",
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Run the benchmark, print the Markdown table and write the outputs."""
    opts = parse_args(argv)
    samples = benchmark(
        DEFAULT_SCENARIO,
        opts.pulse_counts,
        opts.repeats,
        include_default=opts.include_default,
        csv_path=opts.csv_path,
    )
    text = render_markdown(samples, machine_info(), opts.repeats)
    print(text)
    if opts.md_path is not None:
        opts.md_path.parent.mkdir(parents=True, exist_ok=True)
        opts.md_path.write_text(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
