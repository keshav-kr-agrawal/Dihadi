"""One door to the model, so that every answer is recorded and every result can be replayed.

A call is identified by the model revision, the prompt, the image bytes and the length limit.
The reply is appended to recordings/<model>.jsonl. Replaying needs no GPU and no download, and
a call that was never recorded raises instead of being quietly skipped.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

MODEL = "bharatgenai/Patram1.5-7B"
REVISION = "02bef1fe7f87ee19288aacca852a7314567e3d96"


class NotRecorded(LookupError):
    pass


class Made(bytes):
    """A picture made from another one. It is known by how it was made, because image libraries differ in the last bit."""
    made = ""


def made(data: bytes, how: str) -> Made:
    x = Made(data)
    x.made = how
    return x


def key(model: str, revision: str, prompt: str, image: bytes | None, max_new_tokens: int) -> str:
    h = hashlib.sha256()
    for part in (model, revision, prompt, getattr(image, "made", "") or hashlib.sha256(image).hexdigest() if image else "", str(max_new_tokens)):
        h.update(part.encode() + b"\0")
    return h.hexdigest()[:24]


class Reader:
    def __init__(self, folder: str | Path = "recordings", backend=None, model: str = MODEL, revision: str = REVISION, name: str | None = None):
        self.model, self.revision, self.backend = model, revision, backend
        self.path = Path(folder) / f"{name or model.split('/')[-1]}.jsonl"
        self.seen: dict[str, dict] = {}
        if self.path.exists():
            for ln in self.path.read_text(encoding="utf-8").splitlines():
                if ln.strip():
                    r = json.loads(ln)
                    self.seen[r["key"]] = r

    def ask_many(self, calls: list[tuple[str, bytes | None]], max_new_tokens: int = 2048, tag: str = "") -> list[str]:
        keys = [key(self.model, self.revision, p, im, max_new_tokens) for p, im in calls]
        todo = [i for i, k in enumerate(keys) if k not in self.seen]
        todo = list({keys[i]: i for i in todo}.values())
        if todo and self.backend is None:
            raise NotRecorded(f"{len(todo)} of {len(calls)} answers are not in {self.path}. Run with a live model to record them.")
        size = getattr(self.backend, "batch", 1)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        for a in range(0, len(todo), size):
            part = todo[a:a + size]
            t0 = time.time()
            outs = self.backend([calls[i] for i in part], max_new_tokens)
            each = (time.time() - t0) / len(part)
            with open(self.path, "a", encoding="utf-8") as f:
                for i, (text, n_in, n_out) in zip(part, outs):
                    r = dict(key=keys[i], tag=tag, text=text, tokens_in=n_in, tokens_out=n_out, seconds=round(each, 3), setup=getattr(self.backend, "setup", ""))
                    self.seen[keys[i]] = r
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return [self.seen[k]["text"] for k in keys]

    def ask(self, prompt: str, image: bytes | None = None, max_new_tokens: int = 2048, tag: str = "") -> str:
        return self.ask_many([(prompt, image)], max_new_tokens, tag)[0]


class Vllm:
    """A server started the way the Patram model card describes."""

    def __init__(self, url: str | None = None, model: str | None = None, batch: int = 8):
        self.url, self.name, self.batch = (url or os.environ["DIHADI_VLLM_URL"]).rstrip("/"), model or os.environ.get("DIHADI_SERVED", "patram"), batch
        self.setup = os.environ.get("DIHADI_SETUP", "vllm")

    def _one(self, call, n):
        import base64
        import urllib.error
        import urllib.request

        prompt, image = call
        content = [{"type": "text", "text": prompt}]
        if image:
            content.insert(0, {"type": "image_url", "image_url": {"url": ("data:image/png;base64," if image[:4] == b"\x89PNG" else "data:image/jpeg;base64,") + base64.b64encode(image).decode()}})
        body = json.dumps({"model": self.name, "messages": [{"role": "user", "content": content}], "temperature": 0, "max_tokens": n}).encode()
        req = urllib.request.Request(self.url + "/v1/chat/completions", body, {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=int(os.environ.get("DIHADI_TIMEOUT", 900))) as r:
                d = json.load(r)
        except urllib.error.HTTPError as e:
            log = Path("recordings/log_server.txt")  # what the server itself said, before a restart writes over it
            said = [ln for ln in log.read_text(errors="replace").splitlines() if "INFO" not in ln][-60:] if log.exists() else []
            raise RuntimeError("\n".join([f"The server answered {e.code}: {e.read()[:500]!r}", *said])) from None
        u = d.get("usage", {})
        return d["choices"][0]["message"]["content"], u.get("prompt_tokens"), u.get("completion_tokens")

    def __call__(self, calls, n):
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(self.batch) as ex:
            return list(ex.map(lambda c: self._one(c, n), calls))
