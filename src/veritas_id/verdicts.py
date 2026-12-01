"""Verdict enum for /v1/verify responses.

Wire values are lowercase-snake and decoupled from Python member names.
Versioning is via the /v1/ API path only — adding members is additive;
removing or renaming is a breaking change.
"""

from __future__ import annotations

import enum


class Verdict(str, enum.Enum):
    VALID = "valid"
    INVALID_SIGNATURE = "invalid_signature"
    UNTRUSTED_SIGNER = "untrusted_signer"
    NO_MANIFEST = "no_manifest"
    UNSUPPORTED_FORMAT = "unsupported_format"
    PARSE_ERROR = "parse_error"
