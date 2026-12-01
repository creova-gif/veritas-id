"""Unit tests for verify_manifest verdict mapping (T4).

Asserts on verdicts, never fixture bytes — C2PA manifests embed
timestamps so regeneration is not byte-deterministic (eng OV-F11).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from veritas_id.verdicts import Verdict
from veritas_id.verify import verify_manifest

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def test_signed_jpeg_valid_under_dev_anchors() -> None:
    result = verify_manifest(_load("signed.jpg"))
    assert result.verdict == Verdict.VALID
    assert result.manifest_summary is not None


def test_signed_png_valid_under_dev_anchors() -> None:
    result = verify_manifest(_load("signed.png"))
    assert result.verdict == Verdict.VALID


def test_unsigned_jpeg_no_manifest() -> None:
    result = verify_manifest(_load("plain.jpg"))
    assert result.verdict == Verdict.NO_MANIFEST


def test_unsigned_png_no_manifest() -> None:
    result = verify_manifest(_load("plain.png"))
    assert result.verdict == Verdict.NO_MANIFEST


def test_tampered_jpeg_invalid_signature() -> None:
    result = verify_manifest(_load("tampered.jpg"))
    assert result.verdict == Verdict.INVALID_SIGNATURE


def test_signed_without_trust_anchors_is_untrusted_signer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valid crypto + cert not in trust store -> UNTRUSTED_SIGNER, not
    INVALID_SIGNATURE (OV-3: the most common real-world verdict)."""
    monkeypatch.delenv("VERITAS_TRUST_ANCHORS_PATH")
    result = verify_manifest(_load("signed.jpg"))
    assert result.verdict == Verdict.UNTRUSTED_SIGNER


def test_non_media_bytes_parse_error_or_unsupported() -> None:
    result = verify_manifest(b"this is definitely not an image or manifest")
    assert result.verdict in {Verdict.PARSE_ERROR, Verdict.UNSUPPORTED_FORMAT}


def test_truncated_manifest_fails_closed() -> None:
    full = _load("signed.jpg")
    result = verify_manifest(full[: len(full) // 2])
    assert result.verdict != Verdict.VALID


def test_garbage_never_returns_valid() -> None:
    for blob in (b"", b"\x00" * 64, b"\xff\xd8\xff" + b"\x00" * 128):
        result = verify_manifest(blob)
        assert result.verdict != Verdict.VALID


@pytest.mark.parametrize(
    "verdict",
    [v for v in Verdict],
)
def test_enum_wire_values_are_lowercase_snake(verdict: Verdict) -> None:
    assert verdict.value == verdict.value.lower()
    assert "_" not in verdict.value or verdict.value.islower()
