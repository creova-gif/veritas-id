"""Gate-enforcement tests for scoring.gate_passed (ADR-0002 §2)."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from veritas_id import scoring
from veritas_id.scoring import combined_trust_score, gate_passed
from veritas_id.verify import verify_manifest


def _artifact(tmp_path: Path, **overrides: object) -> Path:
    payload = {
        "gate_version": 1,
        "timestamp": datetime.now(UTC).isoformat(),
        "verdict": "PASS",
        "scorer_id": "detector-x",
        "scorer_version": "1.2.3",
        "formula_version": "fv1",
        "w_prov": 0.5,
        "datasets": [
            {"name": "ffpp", "manifest_sha256": "x", "n_pos": 1, "n_neg": 1},
            {"name": "ood", "manifest_sha256": "y", "n_pos": 1, "n_neg": 1},
        ],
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


def test_gate_passed_rejects_missing_required_datasets(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv(
        "VERITAS_GATE_RESULT_PATH",
        str(_artifact(tmp_path, datasets=[{"name": "toy", "n_pos": 1, "n_neg": 1}])),
    )
    assert not gate_passed(scorer_id="detector-x", scorer_version="1.2.3")


def test_gate_passed_rejects_null_datasets(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv(
        "VERITAS_GATE_RESULT_PATH", str(_artifact(tmp_path, datasets=None))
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


# --- ADR-0002 combined-score layer ---


def test_combined_score_blend() -> None:
    # w=0.5: valid+auth .8 -> .9 ; no_manifest+auth .8 -> .65
    s, d = combined_trust_score(0.8, "valid")
    assert s == 0.9 and d is not None and d["provenance"] == 1.0
    s2, _ = combined_trust_score(0.8, "no_manifest")
    assert s2 == 0.65


def test_combined_score_abstention_and_no_score_verdicts() -> None:
    assert combined_trust_score(None, "valid") == (None, None)
    assert combined_trust_score(0.9, "parse_error") == (None, None)
    assert combined_trust_score(0.9, "unsupported_format") == (None, None)


def test_verify_manifest_uses_combined_score(monkeypatch) -> None:
    """Per-verdict policy: scorer sees P(authentic); verify blends it."""

    class FakeScorer:
        scorer_id = "fake"
        scorer_version = "0"
        w_prov = 0.5

        def score(self, data: bytes, mime: str) -> float:
            return 0.8

    monkeypatch.setattr(scoring, "get_scorer", lambda: FakeScorer())
    fixture = Path("tests/fixtures/signed.jpg").read_bytes()
    res = verify_manifest(fixture, "image/jpeg")
    # signed.jpg verifies VALID (dev trust anchors via env in conftest)
    assert res.trust_score is not None
    assert res.trust_score_detail is not None
    assert res.trust_score_detail["authenticity"] == 0.8
