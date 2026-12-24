"""Param 2 Embedding, with every vector recorded so that the search test replays without the model."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

MODEL, REVISION = "bharatgenai/Param2-Embedding-1.4B", "cba1c07aa46a054f97e8a9292e73f54c6a769f16"
ASK = "Retrieve text based on user query."  # the model card's instruction for a query; passages take none


class Embedder:
    def __init__(self, path: str | Path = "recordings/param2.npz", live: str | None = None):
        """live is a folder or a model name to load when a vector is not recorded yet."""
        self.path, self.live, self.model = Path(path), live, None
        self.seen = dict(np.load(self.path)) if self.path.exists() else {}

    def __call__(self, texts: list[str], query: bool = False) -> np.ndarray:
        keys = [hashlib.sha256(f"{REVISION}\0{int(query)}\0{t}".encode()).hexdigest()[:20] for t in texts]
        todo = [i for i, k in enumerate(keys) if k not in self.seen]
        if todo and not self.live:
            raise LookupError(f"{len(todo)} of {len(texts)} vectors are not in {self.path}")
        for n, i in enumerate(todo, 1):
            self.seen[keys[i]] = self._encode(texts[i], query)
            if n % 20 == 0 or n == len(todo):
                np.savez_compressed(self.path, **self.seen)
                print(f"  {n} of {len(todo)} texts embedded", flush=True)
        x = np.stack([self.seen[k] for k in keys]).astype(np.float32)
        return x / np.linalg.norm(x, axis=1, keepdims=True)

    def _encode(self, text: str, query: bool) -> np.ndarray:
        import torch
        from transformers import AutoModel, AutoTokenizer

        if self.model is None:
            kw = dict(trust_remote_code=True, **({} if Path(self.live).exists() else dict(revision=REVISION)))
            self.tok = AutoTokenizer.from_pretrained(self.live, **kw)
            self.model = AutoModel.from_pretrained(self.live, dtype=torch.float32, **kw).eval()
        with torch.inference_mode():
            v = self.model.encode([text], self.tok, **({"instruction": ASK} if query else {}))
        return v[0].float().numpy().astype(np.float16)
