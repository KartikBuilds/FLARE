# Performance baseline

Measured with `scripts/perf_baseline.py` against a real local server (real solc, real Slither, strict
sandbox). FLARE is a one-user local tool, so the baseline is sequential latency; behaviour under a
burst is tested separately (`tests/test_release_load.py`: twelve simultaneous scans with a limit of two
end as 200 or 429 BUSY, at least one is refused, none hang or fail, only completed scans are stored).

Each case is run 10 times one after another, so the "95th percentile" column is in practice the
slowest of the ten.

## Measured: Linux x86_64 cloud container, 2 CPUs reported by `nproc`, Python 3.11 (`perf-linux-x86_64-container.json`)

| Case | Result | Median | 95th percentile |
|---|---|---|---|
| Small vulnerable contract | complete | 0.33 s | 4.47 s (first scan after start-up) |
| Small clean contract | complete | 0.33 s | 0.33 s |
| Does not compile | failed | 0.28 s | 0.38 s |
| Benchmark `ld_v1_parity_wallet` | complete | 0.33 s | 0.48 s |
| `GET /health` | — | 1.3 ms mean | — |

## Measured: GitHub-hosted ubuntu-22.04 runner (CI run 46293665104, job `release-check`)

| Case | Result | Median | 95th percentile |
|---|---|---|---|
| Small vulnerable contract | complete | 0.275 s | 0.319 s |
| Small clean contract | complete | 0.274 s | 0.275 s |
| Does not compile | failed | 0.275 s | 0.388 s |
| Benchmark `ld_v1_parity_wallet` | complete | 0.274 s | 0.278 s |
| `GET /health` | — | 0.9 ms mean | — |

The first scan after start-up can be slower (about 4 s in the container measurement; not seen in CI) while Slither and the compiler load.
The CI job `release-check` re-measures on a GitHub-hosted runner on every push. These numbers describe
the machine they were taken on and are not a promise for other hardware. The default scan time limit
is 30 s (`FLARE_SCAN_TIMEOUT_S`).
