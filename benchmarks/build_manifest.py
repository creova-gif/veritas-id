"""Build manifest.jsonl + extracted frames for eval datasets.

FF++ is video; the detector scores images. This extracts a fixed number
of evenly-spaced frames per video into ``<out>/frames/`` and writes
``<out>/manifest.jsonl`` in the eval_gate contract.

FF++ layout (post-download, uncompressed):

    <root>/original_sequences/youtube/<vid>/<c23|c40|raw>/*.mp4
    <root>/manipulated_sequences/<method>/<c23|c40>/<vid>.mp4
    methods: Deepfakes, Face2Face, FaceSwap, NeuralTextures (+ others)

Usage:
  python benchmarks/build_manifest.py ffpp --root ~/datasets/FaceForensics++ \
      --out ~/datasets/ffpp [--frames-per-video 3] [--methods Deepfakes,...]
  python benchmarks/build_manifest.py images --dir ~/datasets/ood_raw \
      --out ~/datasets/ood [--real-name real] [--fake-name fake]
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}


def _duration_s(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def _extract_frame(video: Path, t: float, dest: Path) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(
        ["ffmpeg", "-y", "-ss", f"{t:.2f}", "-i", str(video),
         "-frames:v", "1", "-q:v", "3", str(dest)],
        capture_output=True, check=False,
    )
    return r.returncode == 0 and dest.is_file() and dest.stat().st_size > 0


def _frame_times(duration: float, n: int) -> list[float]:
    if n <= 1 or duration <= 0:
        return [duration / 2]
    # n evenly spaced points, avoiding the first/last 5% (fade/black edges)
    lo, hi = duration * 0.05, duration * 0.95
    return [lo + (hi - lo) * i / (n - 1) for i in range(n)]


def cmd_ffpp(args: argparse.Namespace) -> int:
    root = Path(args.root)
    out = Path(args.out)
    methods = (
        {m.strip() for m in args.methods.split(",")}
        if args.methods
        else None
    )
    entries: list[dict[str, str]] = []
    videos: list[tuple[Path, str, str]] = []  # (path, label, generator)

    orig = root / "original_sequences" / "youtube"
    if not orig.is_dir():
        raise SystemExit(f"FF++ original_sequences/youtube not found under {root}")
    for v in sorted(orig.rglob("*")):
        if v.suffix.lower() in VIDEO_EXTS:
            videos.append((v, "authentic", "youtube-original"))

    manip = root / "manipulated_sequences"
    for method_dir in sorted(manip.iterdir()) if manip.is_dir() else []:
        if not method_dir.is_dir() or (methods and method_dir.name not in methods):
            continue
        for v in sorted(method_dir.rglob("*")):
            if v.suffix.lower() in VIDEO_EXTS:
                videos.append((v, "manipulated", method_dir.name))

    if not videos:
        raise SystemExit("no videos found")
    print(f"videos: {len(videos)}")

    for i, (video, label, gen) in enumerate(videos, 1):
        try:
            dur = _duration_s(video)
        except subprocess.CalledProcessError:
            print(f"WARN: ffprobe failed: {video}")
            continue
        vid_id = video.stem
        for fi, t in enumerate(_frame_times(dur, args.frames_per_video)):
            rel = f"frames/{label}/{gen}/{vid_id}_f{fi:02d}.jpg"
            dest = out / rel
            if dest.exists() or _extract_frame(video, t, dest):
                entries.append(
                    {
                        "path": rel,
                        "label": label,
                        "source": "ffpp",
                        "generator": gen,
                        "compression": video.parent.name,
                        "video": vid_id,
                    }
                )
        if i % 100 == 0:
            print(f"  {i}/{len(videos)} videos, {len(entries)} frames")

    _write_manifest(out, entries)
    return 0


def cmd_images(args: argparse.Namespace) -> int:
    src = Path(args.dir)
    out = Path(args.out)
    entries: list[dict[str, str]] = []
    exts = {".jpg", ".jpeg", ".png"}
    for cls_dir, label in (
        (args.real_name, "authentic"),
        (args.fake_name, "manipulated"),
    ):
        d = src / cls_dir if cls_dir else src
        if not d.is_dir():
            continue
        for f in sorted(d.rglob("*")):
            if f.suffix.lower() not in exts:
                continue
            rel = f"frames/{label}/{f.relative_to(d)}"
            dest = out / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                try:
                    os.symlink(f.resolve(), dest)
                except OSError:
                    shutil.copy2(f, dest)
            entries.append(
                {"path": rel, "label": label, "source": args.source or src.name}
            )
    if not entries:
        raise SystemExit(f"no images under {src}")
    _write_manifest(out, entries)
    return 0


def cmd_split(args: argparse.Namespace) -> int:
    """Split a manifest into train/eval dirs with GROUP-LEVEL isolation.

    FF++ frames from the same video must never straddle train/eval —
    per-frame random splits leak identity and inflate metrics. Groups
    key on the ``video`` field (ffpp mode) or fall back to one group per
    file for image manifests. Deterministic via --seed.
    """
    import random

    src = Path(args.manifest_dir)
    rows = [
        json.loads(line)
        for line in (src / "manifest.jsonl").read_text().splitlines()
        if line.strip()
    ]
    groups: dict[str, list[dict[str, str]]] = {}
    for r in rows:
        key = str(r.get("video") or r.get("path"))
        groups.setdefault(key, []).append(r)

    keys = sorted(groups)
    rng = random.Random(args.seed)
    rng.shuffle(keys)
    n_eval = max(1, int(len(keys) * args.frac)) if keys else 0
    eval_keys = set(keys[:n_eval])
    train_rows = [r for k in keys if k not in eval_keys for r in groups[k]]
    eval_rows = [r for k in eval_keys for r in groups[k]]

    for out, subset in ((Path(args.out_train), train_rows), (Path(args.out_eval), eval_rows)):
        out.mkdir(parents=True, exist_ok=True)
        # Frames live under <src>/frames (ffpp) or per-class dirs (images);
        # symlink every top-level entry dir so relative paths still resolve.
        for child in src.iterdir():
            if child.name == "manifest.jsonl":
                continue
            link = out / child.name
            if not link.exists():
                try:
                    link.symlink_to(child.resolve())
                except OSError:
                    pass
        (out / "manifest.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in subset)
        )
        n_pos = sum(1 for r in subset if r.get("label") == "manipulated")
        print(f"{out}: {len(subset)} rows ({n_pos} manipulated)")
    return 0


def _write_manifest(out: Path, entries: list[dict[str, str]]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    mf = out / "manifest.jsonl"
    mf.write_text("".join(json.dumps(e) + "\n" for e in entries))
    n_pos = sum(1 for e in entries if e["label"] == "manipulated")
    print(f"wrote {mf}: {len(entries)} rows ({n_pos} manipulated)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("ffpp", help="extract frames from an FF++ tree")
    p.add_argument("--root", required=True, help="FaceForensics++ root dir")
    p.add_argument("--out", required=True, help="output dataset dir")
    p.add_argument("--frames-per-video", type=int, default=3)
    p.add_argument("--methods", default=None, help="comma-separated subset")
    p.set_defaults(fn=cmd_ffpp)

    p = sub.add_parser("images", help="manifest an existing real/fake image tree")
    p.add_argument("--dir", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--real-name", default="real")
    p.add_argument("--fake-name", default="fake")
    p.add_argument("--source", default=None)
    p.set_defaults(fn=cmd_images)

    p = sub.add_parser(
        "split", help="group-safe train/eval split of an existing manifest dir"
    )
    p.add_argument("--manifest-dir", required=True)
    p.add_argument("--out-train", required=True)
    p.add_argument("--out-eval", required=True)
    p.add_argument("--frac", type=float, default=0.2)
    p.add_argument("--seed", type=int, default=0)
    p.set_defaults(fn=cmd_split)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
