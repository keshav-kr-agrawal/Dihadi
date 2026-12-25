"""Was Qwen3-VL held back by our prompt? The blind tests' pages again, with the short prompt its makers give for whole pages.

  python eval/qwen_prompts.py      replay

The free GPU's time ran out before the last pages, so only pages read with both prompts are counted. "Read" means the
figure stands somewhere in the text, as in eval/unseen.py.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from rival import OTHERS, Other  # noqa: E402
from unseen import BLIND, FIELDS, READ, figures  # noqa: E402

from dihadi import pages  # noqa: E402
from dihadi.patram import NotRecorded, Reader  # noqa: E402


def main():
    readers = {"Qwen3-VL, our prompt": Other(ROOT / "recordings", None, **OTHERS["qwen"]), "Qwen3-VL, its own prompt": Other(ROOT / "recordings", None, own=True, **OTHERS["qwen_own"]), "Patram 1.5": Reader(ROOT / "recordings", None)}
    facts = json.loads((ROOT / "data/labels/unseen.json").read_text(encoding="utf-8"))
    seen, none, n, total, late = dict.fromkeys(readers, 0), dict.fromkeys(readers, 0), 0, 0, 0
    for o in json.loads((ROOT / "data/orders/unseen.json").read_text(encoding="utf-8")):
        for p in o["pages"] if o["set"] in BLIND else []:
            want = [f[k] for f in facts if (f["doc"], f["page"]) == (o["id"], p) for k in FIELDS if f[k] is not None]
            try:
                said = {k: figures(r.ask(READ, pages.picture(o["id"], p, ROOT / "data/pages", replay=True), 6000)) for k, r in readers.items()}
            except NotRecorded:
                late += 1
                continue
            n, total = n + 1, total + len(want)
            for k, f in said.items():
                hits = sum(v in f for v in want)
                seen[k], none[k] = seen[k] + hits, none[k] + (bool(want) and not hits)
    print(f"{n} pages of the blind tests with {total} labelled figures. {late} more were not reached with the second prompt\n")
    for k in readers:
        print(f"{k:28}{100 * seen[k] / total:6.1f}% read   {none[k]:3} pages without one of their figures")
    (ROOT / "results/qwen_prompts.json").write_text(json.dumps(dict(pages=n, late=late, figures=total, read=seen, pages_with_none=none), indent=1))


if __name__ == "__main__":
    main()
