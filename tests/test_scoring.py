"""Gate-enforcement tests for scoring.gate_passed (ADR-0002 §2)."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from veritas_id.scoring import gate_passed


def _artifact(tmp_path: Path, **overrides: object) -> Path:
    payload = {
        "gate_version": 1,
        "timestamp": datetime.now(UTC).isoformat(),
        "verdict": "PASS",
        "scorer_id": "detector-x",
        "scorer_version": "1.2.3",
        "formula_version": "fv1",
        "w_prov": 0.5,
        "datasets": [],
        "metrics": {},
    }
    payload.update(overrides)
    p = tmp_path / "gate-result.json"
    p.write_text(json.dumps(payload))
    return p


def test_gate_passed_accepts_fresh_pass(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VERITAS_GATE_RESULT_PATH", str(_artifact(tmp_path)))
    assert gate_passed(scorer_id="detector-x", scorer_version="1.2.3")


def test_gate_passed_rejects_missing_file(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VERITAS_GATE_RESULT_PATH", str(tmp_path / "none.json"))
    assert not gate_passed(scorer_id="d", scorer_version="1")


def test_gate_passed_rejects_fail_verdict(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv(
        "VERITAS_GATE_RESULT_PATH", str(_artifact(tmp_path, verdict="FAIL"))
    )
    assert not gate_passed(scorer_id="detector-x", scorer_version="1.2.3")


def test_gate_passed_rejects_scorer_mismatch(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VERITAS_GATE_RESULT_PATH", str(_artifact(tmp_path)))
    assert not gate_passed(scorer_id="other", scorer_version="1.2.3")
    assert not gate_passed(scorer_id="detector-x", scorer_version="9.9.9")


def test_gate_passed_rejects_stale(tmp_path: Path, monkeypatch) -> None:
    stale = (datetime.now(UTC) - timedelta(days=181)).isoformat()
    monkeypatch.setenv(
        "VERITAS_GATE_RESULT_PATH", str(_artifact(tmp_path, timestamp=stale))
    )
    assert not gate_passed(scorer_id="detector-x", scorer_version="1.2.3")


def test_gate_passed_rejects_unsupported_version(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv(
        "VERITAS_GATE_RESULT_PATH", str(_artifact(tmp_path, gate_version=2))
    )
    assert not gate_passed(scorer_id="detector-x", scorer_version="1.2.3")


def test_null_scorer_always_abstains() -> None:
    from veritas_id.scoring import NullScorer

    assert NullScorer().score(b"x", "image/jpeg") is None
