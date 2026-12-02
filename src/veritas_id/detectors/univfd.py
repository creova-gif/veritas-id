"""UnivFD-style detector (D21): frozen CLIP ViT-B/32 image encoder +
linear probe head, adapted from Ojha et al. CVPR'23.

``score()`` returns P(authentic) = 1 - sigmoid(head(CLIP_image_features)).
The head checkpoint is a local file (``VERITAS_UNIVFD_HEAD``) — a
``state_dict`` or plain ``{"weight": [1,512], "bias": [1]}`` tensor dict
trained so positive logit => fake. Head provenance/version is recorded
as ``scorer_version`` (sha256[:12] of the file) so gate-result.json
artifacts bind to exact weights.

Heavy deps (torch, transformers, pillow) import lazily; the factory
returns None — and ``get_scorer()`` falls back to NullScorer — unless
the ``ml`` extra is installed, weights exist, AND ``gate_passed()``
authorizes this exact scorer version (ADR-0002 §2).
"""

from __future__ import annotations

import hashlib
import io
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

SCORER_ID = "univfd-vitb32"
_CLIP_MODEL = "openai/clip-vit-base-patch32"
_HEAD_ENV = "VERITAS_UNIVFD_HEAD"
_MODEL_ENV = "VERITAS_UNIVFD_MODEL"
_MIME_EXTS = {"image/jpeg", "image/png"}


def _clip_model() -> str:
    return os.environ.get(_MODEL_ENV, _CLIP_MODEL)


def _scorer_id() -> str:
    """Scorer identity includes the backbone — a different CLIP model is a
    different scorer and must not share a gate artifact."""
    model = _clip_model()
    if model == _CLIP_MODEL:
        return SCORER_ID
    tag = model.rsplit("/", 1)[-1].removeprefix("clip-").replace("-", "")
    return f"univfd-{tag}"


class UnivFDRuntimeError(RuntimeError):
    """Raised when the detector cannot produce a score."""


class _UnivFDScorer:
    """P(authentic) scorer. Loads ~600MB CLIP + tiny head once."""

    scorer_id = SCORER_ID

    def __init__(self, scorer_version: str) -> None:
        self.scorer_version = scorer_version
        self.formula_version = "fv1"
        self.w_prov = 0.5
        self._model: Any = None
        self._processor: Any = None
        self._head: Any = None

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        import torch
        from transformers import AutoImageProcessor, AutoModel

        head_path = Path(os.environ[_HEAD_ENV])
        model_name = _clip_model()
        # AutoModel/AutoProcessor cover CLIP and SigLIP families; both
        # expose get_image_features returning pooled image embeddings.
        self._model = AutoModel.from_pretrained(model_name)
        self._model.eval()
        self._processor = AutoImageProcessor.from_pretrained(model_name)
        state = torch.load(head_path, map_location="cpu", weights_only=True)
        if "state_dict" in state:
            state = state["state_dict"]
        # Accept {weight,bias} directly or a single Linear's keys.
        weight = state.get("weight", state.get("linear.weight"))
        bias = state.get("bias", state.get("linear.bias"))
        if weight is None or bias is None:
            raise UnivFDRuntimeError("head checkpoint lacks weight/bias")
        self._head = torch.nn.Linear(weight.shape[1], 1)
        self._head.weight = torch.nn.Parameter(weight.reshape(1, -1).float())
        self._head.bias = torch.nn.Parameter(bias.reshape(1).float())
        self._head.eval()

    def score(self, data: bytes, mime_type: str) -> float | None:
        """P(authentic) in [0,1]; None on decode/model failure."""
        if mime_type not in _MIME_EXTS:
            return None
        try:
            import torch
            from PIL import Image

            self._ensure_loaded()
            img = Image.open(io.BytesIO(data)).convert("RGB")
            inputs = self._processor(images=img, return_tensors="pt")
            with torch.no_grad():
                out = self._model.get_image_features(**inputs)
                feats = getattr(out, "pooler_output", out)
                # HF CLIP pooler_output is NOT unit-norm (~11.6); the head
                # is trained on L2-normalized features (train_head.py).
                feats = torch.nn.functional.normalize(feats.float(), dim=-1)
                logit = self._head(feats).squeeze(-1)
                p_fake = float(torch.sigmoid(logit).item())
            return round(min(max(1.0 - p_fake, 0.0), 1.0), 4)
        except Exception:  # noqa: BLE001 - detector failure = abstain, never fabricate
            return None


def _head_version(head_path: str) -> str:
    return hashlib.sha256(Path(head_path).read_bytes()).hexdigest()[:12]


@lru_cache(maxsize=1)
def create_univfd_scorer() -> _UnivFDScorer | None:
    """Factory: returns a scorer only when deps+weights+gate all allow.

    Cached — model weights load once per process. Returns None on any
    missing prerequisite so callers fall back to NullScorer.
    """
    head = os.environ.get(_HEAD_ENV)
    if not head or not Path(head).is_file():
        return None
    try:
        import torch  # noqa: F401
        import transformers  # noqa: F401
    except ImportError:
        return None
    from veritas_id.scoring import gate_passed

    version = _head_version(head)
    scorer_id = _scorer_id()
    # VERITAS_EVAL_MODE=1 is set only by benchmarks/eval_gate.py: the gate
    # must evaluate a candidate BEFORE a PASS artifact can exist
    # (bootstrap). Production paths never set it.
    if os.environ.get("VERITAS_EVAL_MODE") != "1" and not gate_passed(
        scorer_id=scorer_id, scorer_version=version
    ):
        return None
    scorer = _UnivFDScorer(version)
    scorer.scorer_id = scorer_id
    return scorer
