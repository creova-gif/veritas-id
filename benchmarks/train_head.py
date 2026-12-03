"""Train the UnivFD linear-probe head on frozen CLIP features.

Produces the ``VERITAS_UNIVFD_HEAD`` checkpoint consumed by
``src/veritas_id/detectors/univfd.py``: a ``{"weight": [1,D], "bias": [1]}``
torch file where positive logit => manipulated/fake (the adapter returns
P(authentic) = 1 - sigmoid(logit)).

Input is any manifest.jsonl dataset dir in the eval_gate contract
({"path","label",...} per line; label 1 = manipulated). Features are
cached next to the output as ``<out>.features.npz`` keyed by manifest
sha256, so re-runs after the first are seconds, not minutes.

Usage:
  PYTHONPATH=src .venv/bin/python benchmarks/train_head.py \
      --manifest /path/to/trainset --out /path/to/head.pt \
      [--model openai/clip-vit-base-patch32] [--epochs 20]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import numpy as np
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "benchmarks"))

from eval_gate import IMAGE_EXTS, _load_manifest


def _extract_features(
    model: Any, processor: Any, entries: list[dict[str, Any]], batch: int
) -> tuple[np.ndarray, np.ndarray]:
    feats: list[np.ndarray] = []
    labels: list[int] = []
    skipped = 0
    for i in range(0, len(entries), batch):
        chunk = entries[i : i + batch]
        images = []
        ys = []
        for e in chunk:
            p = Path(str(e["_abspath"]))
            if not p.is_file() or p.suffix.lower() not in IMAGE_EXTS:
                skipped += 1
                continue
            try:
                images.append(Image.open(p).convert("RGB"))
                ys.append(int(e["_y"]))
            except (OSError, ValueError):
                skipped += 1
        if not images:
            continue
        inputs = processor(images=images, return_tensors="pt")  # type: ignore[operator]
        with torch.no_grad():
            out = model.get_image_features(**inputs)  # type: ignore[attr-defined]
            f = getattr(out, "pooler_output", out)
            f = torch.nn.functional.normalize(f.float(), dim=-1)
        feats.append(f.numpy())
        labels.extend(ys)
    if skipped:
        print(f"WARN: skipped {skipped} unreadable/non-image entries")
    if not feats:
        raise ValueError("no usable images in manifest")
    return np.concatenate(feats), np.asarray(labels, dtype=np.float32)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", required=True, help="dataset dir with manifest.jsonl")
    ap.add_argument("--out", required=True, help="output head .pt path")
    ap.add_argument("--model", default="openai/clip-vit-base-patch32")
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument(
        "--val-frac",
        type=float,
        default=0.0,
        help="hold out this fraction for val AUC reporting (0=off)",
    )
    args = ap.parse_args()

    from transformers import AutoImageProcessor, AutoModel

    entries, manifest_sha = _load_manifest(args.manifest, "train")
    cache = Path(args.out).with_suffix(".features.npz")
    X: np.ndarray | None = None
    y: np.ndarray | None = None
    if cache.is_file():
        z = np.load(cache)
        if str(z["manifest_sha"]) == manifest_sha:
            X, y = z["X"], z["y"]
            print(f"cache hit: {cache} ({len(y)} samples)")
    if X is None or y is None:
        model = AutoModel.from_pretrained(args.model).eval()
        processor = AutoImageProcessor.from_pretrained(args.model)
        X, y = _extract_features(model, processor, entries, args.batch)
        np.savez(cache, X=X, y=y, manifest_sha=manifest_sha)
        print(f"features: {X.shape}, cached -> {cache}")

    n_pos = int(y.sum())
    if n_pos == 0 or n_pos == len(y):
        raise ValueError("manifest needs both classes")
    print(f"train: n={len(y)} pos={n_pos} neg={len(y) - n_pos}")

    xt = torch.from_numpy(X)
    yt = torch.from_numpy(y).unsqueeze(1)
    n = len(xt)
    g = torch.Generator().manual_seed(0)
    perm = torch.randperm(n, generator=g)
    n_val = int(n * args.val_frac) if args.val_frac > 0 else 0
    val_idx = perm[:n_val]
    tr_idx = perm[n_val:] if n_val else perm
    head = torch.nn.Linear(X.shape[1], 1)
    opt = torch.optim.AdamW(head.parameters(), lr=args.lr, weight_decay=1e-4)
    loss_fn = torch.nn.BCEWithLogitsLoss()
    head.train()
    for ep in range(args.epochs):
        batch_perm = tr_idx[torch.randperm(len(tr_idx))]
        total = 0.0
        for i in range(0, len(batch_perm), args.batch):
            idx = batch_perm[i : i + args.batch]
            opt.zero_grad()
            loss = loss_fn(head(xt[idx]), yt[idx])
            loss.backward()
            opt.step()
            total += loss.item() * len(idx)
        if ep % 5 == 0 or ep == args.epochs - 1:
            msg = f"epoch {ep}: loss={total / len(tr_idx):.4f}"
            if n_val:
                head.eval()
                with torch.no_grad():
                    pv = torch.sigmoid(head(xt[val_idx])).squeeze()
                    yv = yt[val_idx].squeeze()
                    order = pv.argsort()
                    ranks = torch.empty(n_val, dtype=torch.double)
                    ranks[order] = torch.arange(
                        1, n_val + 1, dtype=torch.double
                    )
                    npos = float((yv == 1).sum())
                    nneg = n_val - npos
                    auc = (
                        (ranks[yv == 1].sum() - npos * (npos + 1) / 2)
                        / (npos * nneg)
                    ).item() if npos and nneg else float("nan")
                head.train()
                msg += f" val_auc={auc:.4f}"
            print(msg)
    head.eval()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "weight": head.weight.detach(),
            "bias": head.bias.detach(),
            "meta": {
                "backbone": args.model,
                "manifest_sha256": manifest_sha,
                "n": len(y),
                "n_pos": n_pos,
                "epochs": args.epochs,
                "val_frac": args.val_frac,
            },
        },
        out,
    )
    print(f"wrote {out} (sha256[:12] binds scorer_version)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
