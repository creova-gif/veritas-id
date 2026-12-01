"""C2PA manifest signing (dev/demo path).

Wave-1 scope: demo/dev certs only — production cert custody is out of
scope (ADR-001). Signing is offline: ``ta_url=None`` was spike-verified
on c2pa-python 0.39.0, so no timestamp authority network call occurs.

Cert requirements (spike-verified): EC P-256 key in PKCS#8 PEM
("BEGIN PRIVATE KEY"), a v3 cert chain (CA:TRUE CA + leaf), and the
manifest action must carry ``digitalSourceType``. ``Builder.sign``
returns the manifest bytes while the signed ASSET is written to the
``dest`` stream — do not confuse the two.
"""

from __future__ import annotations

import io
import os
from pathlib import Path

_DIGITAL_SOURCE_TYPE = (
    "http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"
)


def _require_env_path(name: str) -> Path:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is not set")
    return Path(value)


def sign_asset(data: bytes, mime_type: str) -> tuple[bytes, bytes]:
    """Sign ``data`` and return ``(signed_asset_bytes, manifest_bytes)``.

    Requires VERITAS_SIGN_CERT_PATH (PEM chain) and VERITAS_SIGN_KEY_PATH
    (PKCS#8 PEM). Raises RuntimeError/c2pa.C2paError on failure.
    """
    import c2pa  # lazy (D14)

    cert_chain = _require_env_path("VERITAS_SIGN_CERT_PATH").read_bytes()
    private_key = _require_env_path("VERITAS_SIGN_KEY_PATH").read_bytes()

    # c2pa-python ships no py.typed marker (eng D13); calls are untyped.
    signer_info = c2pa.C2paSignerInfo(  # type: ignore[no-untyped-call]
        alg=c2pa.C2paSigningAlg.ES256,
        sign_cert=cert_chain,
        private_key=private_key,
        ta_url=None,
    )
    signer = c2pa.Signer.from_info(signer_info)
    try:
        with c2pa.Context() as ctx, c2pa.Builder({}, ctx) as builder:
            builder.set_intent(c2pa.C2paBuilderIntent.CREATE)
            builder.add_action(
                {"action": "c2pa.created", "digitalSourceType": _DIGITAL_SOURCE_TYPE}
            )
            dest = io.BytesIO()
            manifest = builder.sign(
                signer, mime_type, io.BytesIO(data), dest
            )
            return dest.getvalue(), manifest or b""
    finally:
        signer.close()
