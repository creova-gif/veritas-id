"""Generate test/demo fixtures: dev CA + leaf, signed JPEG/PNG assets.

Keys are generated into a temp dir and NEVER committed (AGENTS.md:9).
Committed outputs: tests/fixtures/{ca.pem,signed.jpg,signed.png,plain.jpg,
plain.png,tampered.jpg}. Regeneration produces different bytes (C2PA
embeds timestamps) — tests assert on verdicts, not fixture bytes.

Usage: .venv/bin/python tools/gen_fixtures.py
Requires: c2pa-python, pillow, openssl on PATH.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"


def run(cmd: list[str], **kw) -> None:
    subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


def openssl(args: list[str], cwd: Path) -> None:
    run(["openssl", *args], cwd=cwd)


def gen_certs(workdir: Path) -> tuple[Path, Path, Path]:
    """Return (ca_pem, chain_pem, leaf_pkcs8_pem)."""
    ca_key = workdir / "ca.key"
    ca_pem = workdir / "ca.pem"
    leaf_key = workdir / "leaf.key"
    leaf_csr = workdir / "leaf.csr"
    leaf_pem = workdir / "leaf.pem"
    chain = workdir / "chain.pem"
    leaf8 = workdir / "leaf8.pem"

    openssl(["ecparam", "-genkey", "-name", "prime256v1", "-noout", "-out", str(ca_key)], workdir)
    openssl(
        [
            "req", "-x509", "-new", "-key", str(ca_key), "-out", str(ca_pem),
            "-days", "3650", "-subj", "/CN=Veritas Test CA",
            "-addext", "basicConstraints=critical,CA:TRUE",
            "-addext", "keyUsage=critical,keyCertSign,cRLSign",
        ],
        workdir,
    )
    openssl(["ecparam", "-genkey", "-name", "prime256v1", "-noout", "-out", str(leaf_key)], workdir)
    openssl(["req", "-new", "-key", str(leaf_key), "-out", str(leaf_csr), "-subj", "/CN=veritas-test-signer"], workdir)
    ext = workdir / "leaf.ext"
    ext.write_text(
        "basicConstraints=critical,CA:FALSE\n"
        "keyUsage=critical,digitalSignature\n"
        "extendedKeyUsage=emailProtection\n"
        "subjectKeyIdentifier=hash\n"
        "authorityKeyIdentifier=keyid\n"
    )
    openssl(
        [
            "x509", "-req", "-sha256", "-in", str(leaf_csr), "-CA", str(ca_pem),
            "-CAkey", str(ca_key), "-CAcreateserial", "-out", str(leaf_pem),
            "-days", "365", "-extfile", str(ext),
        ],
        workdir,
    )
    chain.write_bytes(leaf_pem.read_bytes() + ca_pem.read_bytes())
    openssl(["pkcs8", "-topk8", "-nocrypt", "-in", str(leaf_key), "-out", str(leaf8)], workdir)
    return ca_pem, chain, leaf8


def main() -> int:
    from PIL import Image

    FIXTURES.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        workdir = Path(td)
        ca_pem, chain_pem, leaf8 = gen_certs(workdir)

        # Plain assets
        img = Image.new("RGB", (64, 64), (200, 30, 30))
        plain_jpg = workdir / "plain.jpg"
        plain_png = workdir / "plain.png"
        img.save(plain_jpg, "JPEG")
        img.save(plain_png, "PNG")

        # Signed assets via veritas_id.sign (env-based cert paths)
        os.environ["VERITAS_SIGN_CERT_PATH"] = str(chain_pem)
        os.environ["VERITAS_SIGN_KEY_PATH"] = str(leaf8)
        sys.path.insert(0, str(ROOT / "src"))
        from veritas_id.sign import sign_asset

        signed_jpg, _ = sign_asset(plain_jpg.read_bytes(), "image/jpeg")
        signed_png, _ = sign_asset(plain_png.read_bytes(), "image/png")

        # Tampered: flip a byte inside the JPEG scan data (between SOS and
        # the trailing manifest boxes) so structure stays parseable but the
        # c2pa content hash mismatches -> INVALID_SIGNATURE, not PARSE_ERROR.
        tampered = bytearray(signed_jpg)
        tampered[len(tampered) // 2 + 5000] ^= 0xFF
        tampered = bytes(tampered)

        (FIXTURES / "ca.pem").write_bytes(ca_pem.read_bytes())
        (FIXTURES / "signed.jpg").write_bytes(signed_jpg)
        (FIXTURES / "signed.png").write_bytes(signed_png)
        (FIXTURES / "plain.jpg").write_bytes(plain_jpg.read_bytes())
        (FIXTURES / "plain.png").write_bytes(plain_png.read_bytes())
        (FIXTURES / "tampered.jpg").write_bytes(tampered)

    print("fixtures written to", FIXTURES)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
