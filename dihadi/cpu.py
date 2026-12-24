"""Patram on an ordinary computer with 16 GB of memory and no graphics card.

The language model's weights are held in 8 bits, one scale per row. Everything else, including the
vision tower, stays in 16 bits as published. It is slow (minutes a page) and its answers can differ
slightly from the published model's, so recordings made with it say so and are kept apart.
"""
from __future__ import annotations

import gc
import json
import os
from pathlib import Path

import torch
from torch import nn

from .patram import MODEL, REVISION


class Linear8(nn.Module):
    def __init__(self, w: torch.Tensor):
        super().__init__()
        self.out_features, self.in_features = w.shape
        w = w.float()
        scale = (w.abs().amax(1).clamp(min=1e-8) / 126).to(torch.bfloat16).float()  # a scale that 16 bits hold exactly
        self.register_buffer("w", (w / scale[:, None]).round_().clamp_(-127, 127).to(torch.int8))
        self.register_buffer("s", scale.to(torch.bfloat16))

    def forward(self, x):
        if x[..., 0].numel() > 32:  # a whole page at once: unpack to 16 bits, which newer processors multiply far faster
            w = torch.empty(self.w.shape, dtype=torch.bfloat16)
            for a in range(0, len(w), 1024):  # in slices, so the unpacked copy never needs 32 bits all at once
                w[a:a + 1024] = self.w[a:a + 1024].float() * self.s[a:a + 1024, None].float()
            return nn.functional.linear(x.to(torch.bfloat16), w).to(x.dtype)
        y = torch._weight_int8pack_mm(x.reshape(-1, self.in_features).to(torch.bfloat16).contiguous(), self.w, self.s)
        return y.reshape(*x.shape[:-1], self.out_features).to(x.dtype)


def load(folder: str | None = None):
    from accelerate import init_empty_weights
    from safetensors import safe_open
    from transformers import AutoConfig, AutoModelForImageTextToText, AutoProcessor, GenerationConfig

    folder = folder or os.environ.get("PATRAM_MODEL")
    if not folder:
        from huggingface_hub import snapshot_download

        folder = snapshot_download(MODEL, revision=REVISION)
    folder = Path(folder)
    cfg = AutoConfig.from_pretrained(folder, trust_remote_code=True)
    with init_empty_weights(include_buffers=False):
        model = AutoModelForImageTextToText.from_config(cfg, trust_remote_code=True, dtype=torch.bfloat16)
    files: dict[str, list[str]] = {}
    for k, f in json.loads((folder / "model.safetensors.index.json").read_text())["weight_map"].items():
        files.setdefault(f, []).append(k)
    for f, keys in files.items():
        with safe_open(folder / f, "pt") as st:
            for k in keys:
                parent, name = k.rsplit(".", 1)
                mod = model.get_submodule(parent)
                w = st.get_tensor(k)
                if isinstance(mod, nn.Linear) and (k.startswith("model.language_model.layers") or k.startswith("lm_head")):
                    up, leaf = parent.rsplit(".", 1) if "." in parent else ("", parent)
                    setattr(model.get_submodule(up) if up else model, leaf, Linear8(w))
                else:
                    mod._parameters[name] = nn.Parameter(w.to(torch.bfloat16).clone(), requires_grad=False)
                del w
        gc.collect()
    left = [n for n, p in model.named_parameters() if p.is_meta] + [n for n, b in model.named_buffers() if b.is_meta]
    if left:
        raise RuntimeError(f"weights missing from the download: {left[:5]}")
    model.generation_config = GenerationConfig.from_pretrained(folder)  # says where an answer ends
    return model.eval(), AutoProcessor.from_pretrained(folder, trust_remote_code=True)
