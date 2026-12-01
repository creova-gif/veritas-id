"""Verify one asset end-to-end via the HTTP API (smoke path).

Usage:
    VERITAS_TRUST_ANCHORS_PATH=tests/fixtures/ca.pem \
    .venv/bin/uvicorn api.main:app --port 8000 &
    .venv/bin/python demo/demo.py tests/fixtures/signed.jpg
"""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000"


def verify(path: Path) -> dict:
    boundary = "----veritasdemo"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
        "Content-Type: image/jpeg\r\n\r\n"
    ).encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        f"{BASE}/v1/verify",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def main() -> int:
    assets = [Path(a) for a in sys.argv[1:]] or sorted(
        (Path(__file__).parent.parent / "tests" / "fixtures").glob("*.jpg")
    )
    failures = 0
    for asset in assets:
        try:
            result = verify(asset)
        except Exception as exc:  # noqa: BLE001 - demo reports, never crashes mid-list
            print(f"{asset.name}: ERROR {exc}")
            failures += 1
            continue
        print(f"{asset.name}: verdict={result['verdict']} "
              f"trust_score={result['trust_score']}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
