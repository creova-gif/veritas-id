"""Detector adapters — Wave-2 authenticity scorers (D21).

Each adapter implements ``veritas_id.scoring.TrustScorer`` and returns
P(authentic) in [0, 1] (or None on abstention). Heavy deps (torch,
transformers) are imported lazily inside the factory so the API and
test suite run without the ``ml`` extra installed.
"""
