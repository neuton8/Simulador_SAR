# Processor benchmark

Host severo-Inspiron-15-3511, CPU 11th Gen Intel(R) Core(TM) i5-1135G7 @ 2.40GHz, 4 physical cores, 7.0 GiB RAM, Python 3.14.3, NumPy 2.5.4, 2026-11-21 06:45 UTC.

Median of 3 repeat(s); every run computed in full (no extrapolation); times are block calls only (core/graph.py evaluate); processor time excludes Raw data.

Command: `cd api && uv run python scripts/benchmark_processors.py`

| N_a | N_r | Raw data (s) | RDA (s) | Time-domain RDA (s) | BP targets (s) | BP targets (µs/px) | BP full (s) | BP full (µs/px) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 256 | 1203 | 0.016 | 0.068 | 0.526 | 0.442 | 21.7 | 7.200 | 23.1 |
| 512 | 1205 | 0.032 | 0.140 | 0.795 | 0.923 | 46.8 | 34.581 | 55.8 |
| 1024 | 1208 | 0.064 | 0.268 | 1.317 | 2.019 | 102.5 | 129.100 | 104.1 |
| 2048 | 1214 | 0.143 | 0.585 | 2.606 | 3.948 | 202.0 | 381.361 | 153.1 |
| 4096 | 1227 | 0.289 | 1.235 | 5.487 | 4.634 | 203.0 | 911.369 | 181.1 |
| 4591 (default) | 1231 | 0.325 | 1.396 | 6.151 | 4.977 | 208.9 | 1038.666 | 183.5 |

CSV: docs/benchmarks/processors.csv
