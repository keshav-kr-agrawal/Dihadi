"""Connect to a running model: a vLLM server if DIHADI_VLLM_URL is set, otherwise Transformers here."""
from __future__ import annotations

import io
import os

from .patram import MODEL, REVISION, Vllm


class Local:
    """Patram on this machine's GPUs, greedy, one page at a time."""

    batch = 1

    def __init__(self):
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

        self.torch = torch
        bf16 = torch.cuda.is_available() and torch.cuda.get_device_capability()[0] >= 8
        dtype = torch.bfloat16 if bf16 else torch.float16
        kw = dict(revision=REVISION, trust_remote_code=True)
        self.proc = AutoProcessor.from_pretrained(MODEL, **kw)
        self.model = AutoModelForImageTextToText.from_pretrained(MODEL, dtype=dtype, device_map="auto", **kw).eval()
        gpus = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
        self.setup = f"transformers {str(dtype)[6:]} on {len(gpus)}x {gpus[0] if gpus else 'cpu'}"

    def __call__(self, calls, n):
        from PIL import Image

        out = []
        for prompt, image in calls:
            content = [{"type": "text", "text": prompt}]
            if image:
                content.insert(0, {"type": "image", "image": Image.open(io.BytesIO(image)).convert("RGB")})
            x = self.proc.apply_chat_template([{"role": "user", "content": content}], add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors="pt")
            x = {k: (v.to(self.model.device, self.model.dtype) if v.is_floating_point() else v.to(self.model.device)) if hasattr(v, "to") else v for k, v in x.items()}
            with self.torch.inference_mode():
                y = self.model.generate(**x, max_new_tokens=n, do_sample=False)
            m = x["input_ids"].shape[1]
            out.append((self.proc.tokenizer.decode(y[0, m:], skip_special_tokens=True).strip(), int(m), int(y.shape[1] - m)))
        return out


def connect():
    return Vllm() if os.environ.get("DIHADI_VLLM_URL") else Local()
