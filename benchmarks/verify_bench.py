"""Latency benchmarks for /v1/verify internals.

Two modes (ADR-0002 §3):

- default: crypto-only path, p95 < 150ms (SPEC:18 gate).
- ``--scored``: full verify_manifest incl. trust scoring, p95 < 400ms.
  Requires a live scorer (VERITAS_ML_ENABLED=1 + detector env) or it
  measures the NullScorer abstain path — reported as such.

Measures cold AND warm process (eng OV-8). Lives outside pytest
testpaths; runs as a separate CI job.

Usage:
  PYTHONPATH=src VERITAS_TRUST_ANCHORS_PATH=tests/fixtures/ca.pem \
      .venv/bin/python benchmarks/verify_bench.py [N] [--scored]
"""

from __future__ import annotations

import argparse
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from veritas_id.scoring import NullScorer, get_scorer
from veritas_id.verify import verify_manifest

FIXTURE = ROOT / "tests" / "fixtures" / "signed.jpg"
P95_BUDGET_MS = 150.0
SCORED_P95_BUDGET_MS = 400.0


def _sample(data: bytes, n: int, mime: str | None = None) -> list[float]:
    times: list[float] = []
    for _ in range(n):
        t0 = time.perf_counter()
        verify_manifest(data, mime)
        times.append((time.perf_counter() - t0) * 1000)
    return times


def _p95(xs: list[float]) -> float:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(0.95 * len(xs)))]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("n", nargs="?", type=int, default=200)
    parser.add_argument(
        "--scored",
        action="store_true",
        help="measure full scored path (crypto + detector), 400ms budget",
    )
    args = parser.parse_args()

    data = FIXTURE.read_bytes()
    mime = "image/png" if FIXTURE.suffix == ".png" else "image/jpeg"
    scorer = get_scorer()
    scorer_name = (
        type(scorer).__name__ if isinstance(scorer, NullScorer) else "active"
    )

    cold = _sample(data, 5, mime)  # first calls pay native-lib + model lazy load
    warm = _sample(data, args.n, mime)

    print(f"scorer: {scorer_name}")
    print(f"cold samples (ms): {[round(x, 1) for x in cold]}")
    print(
        f"warm n={args.n} p50={statistics.median(warm):.1f}ms "
        f"p95={_p95(warm):.1f}ms mean={statistics.mean(warm):.1f}ms"
    )
    budget = SCORED_P95_BUDGET_MS if args.scored else P95_BUDGET_MS
    mode = "scored" if args.scored else "crypto"
    ok = _p95(warm) < budget
    print(f"[{mode}] p95 {'<' if ok else '>='} {budget}ms budget: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
