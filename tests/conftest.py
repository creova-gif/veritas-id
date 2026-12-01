"""Shared test fixtures.

Sets env BEFORE any api/veritas_id imports happen (imports occur inside
test functions/fixtures, after this module is loaded).
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"

os.environ.setdefault("VERITAS_TRUST_ANCHORS_PATH", str(FIXTURES / "ca.pem"))
os.environ.setdefault("VERITAS_RATE_LIMIT", "5/minute")
