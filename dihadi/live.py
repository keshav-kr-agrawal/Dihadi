"""Connect to a running model: a vLLM server if DIHADI_VLLM_URL is set, otherwise Transformers here."""
from __future__ import annotations

import io
import os

from .patram import MODEL, REVISION, Vllm


class Local:
    """Patram on this machine, greedy, one page at a time, called the way its model card shows."""

    batch = 1

    def __init__(self):
        import torch

        self.torch = torch
        if not torch.cuda.is_available():
            from . import cpu

            self.model, self.proc = cpu.load()
            self.setup = "transformers, language weights in 8 bits, cpu"
            return
        from transformers import AutoModelForImageTextToText, AutoProcessor

        bf16 = torch.cuda.get_device_capability()[0] >= 8
        dtype = torch.bfloat16 if bf16 else torch.float16
        kw = dict(revision=REVISION, trust_remote_code=True)
        self.proc = AutoProcessor.from_pretrained(MODEL, **kw)
        self.model = AutoModelForImageTextToText.from_pretrained(MODEL, dtype=dtype, device_map="auto", **kw).eval()
        gpus = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
        self.setup = f"transformers, {str(dtype)[6:]}, {len(gpus)}x {gpus[0]}"

    def __call__(self, calls, n):
        from PIL import Image

        out = []
        for prompt, image in calls:
            content = ([{"type": "image"}] if image else []) + [{"type": "text", "text": prompt}]
            text = self.proc.tokenizer.apply_chat_template([{"role": "user", "content": content}], tokenize=False, add_generation_prompt=True)
            kw = {"images": [Image.open(io.BytesIO(image)).convert("RGB")]} if image else {}
            x = self.proc(text=text, return_tensors="pt", **kw).to(self.model.device)
            with self.torch.inference_mode():
                y = self.model.generate(**x, max_new_tokens=n, do_sample=False, temperature=None)
            m = x["input_ids"].shape[1]
            out.append((self.proc.post_process_image_text_to_text(y[:, m:])[0].strip(), int(m), int(y.shape[1] - m)))
            if not self.torch.cuda.is_available():  # a 16 GB machine has little to spare, so give memory back after each page
                import ctypes
                import gc

                del x, y
                gc.collect()
                try:
                    ctypes.CDLL("libc.so.6").malloc_trim(0)
                except OSError:
                    pass
        return out


def connect():
    return Vllm() if os.environ.get("DIHADI_VLLM_URL") else Local()
