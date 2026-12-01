"""Latency benchmark: p95 crypto verify <150ms (SPEC:18 gate, crypto path).

Measures cold AND warm process (eng OV-8). Lives outside pytest testpaths;
runs as a separate CI job. Wave-1 target is [estimated] — job is
non-blocking until a baseline exists (eng OV-F15).

Usage: PYTHONPATH=src VERITAS_TRUST_ANCHORS_PATH=tests/fixtures/ca.pem \
       .venv/bin/python benchmarks/verify_bench.py [N]
"""

from __future__ import annotations

import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from veritas_id.verify import verify_manifest  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "signed.jpg"
P95_BUDGET_MS = 150.0


def _sample(data: bytes, n: int) -> list[float]:
    times: list[float] = []
    for _ in range(n):
        t0 = time.perf_counter()
        verify_manifest(data)
        times.append((time.perf_counter() - t0) * 1000)
    return times


def _p95(xs: list[float]) -> float:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(0.95 * len(xs)))]


def main() -> int:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    data = FIXTURE.read_bytes()

    cold = _sample(data, 5)  # first calls pay native-lib lazy load
    warm = _sample(data, n)

    print(f"cold samples (ms): {[round(x, 1) for x in cold]}")
    print(f"warm n={n} p50={statistics.median(warm):.1f}ms "
          f"p95={_p95(warm):.1f}ms mean={statistics.mean(warm):.1f}ms")
    ok = _p95(warm) < P95_BUDGET_MS
    print(f"p95 {'<' if ok else '>='} {P95_BUDGET_MS}ms budget: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
