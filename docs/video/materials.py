"""Makes docs/video/build, the pictures the film is drawn from. Everything comes from the repository's own files.

  python docs/video/materials.py      needs pdftoppm, node with playwright, npm, opencv, and a server on port 8123
"""
import json
import pathlib
import subprocess
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

HERE = pathlib.Path(__file__).parent
ROOT, B = HERE.parents[1], HERE / "build"
for d in ("pg", "alt", "sh"):
    (B / d).mkdir(parents=True, exist_ok=True)
run = lambda *a, **k: subprocess.run([str(x) for x in a], check=True, **k)
pdf = lambda name, out, *a: run("pdftoppm", "-jpeg", "-jpegopt", "quality=86", *a, ROOT / f"data/orders/{name}.pdf", B / out)
save = lambda name, im: cv2.imwrite(str(B / name), im, [1, 86])
data = json.loads((ROOT / "web/data.js").read_text(encoding="utf-8").split("const DATA = ", 1)[1].split(";\nif (typeof", 1)[0])


def sharp(order, page, out):
    """The same page at twice the size, laid exactly over the picture whose cells are marked."""
    pdf(order, out, "-f", page, "-l", page, "-scale-to-x", 2830, "-scale-to-y", 4000, "-singlefile")
    big, small = cv2.imread(str(B / f"{out}.jpg")), cv2.imread(str(ROOT / f"data/pages/{order}_p{page}.jpg"), 0)
    h, w = small.shape
    sift = cv2.SIFT_create(4000)
    k1, d1 = sift.detectAndCompute(cv2.resize(cv2.cvtColor(big, cv2.COLOR_BGR2GRAY), (w, h)), None)
    k2, d2 = sift.detectAndCompute(small, None)
    good = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < 0.7 * b.distance]
    H, _ = cv2.findHomography(np.float32([k1[m.queryIdx].pt for m in good]), np.float32([k2[m.trainIdx].pt for m in good]), cv2.RANSAC, 3)
    save(f"{out}.jpg", cv2.warpPerspective(big, np.diag([2, 2, 1.0]) @ H @ np.diag([w / big.shape[1], h / big.shape[0], 1.0]), (w * 2, h * 2), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE))


with ThreadPoolExecutor(4) as pool:
    list(pool.map(lambda o: pdf(o, f"pg/{o}", "-scale-to-x", 420, "-scale-to-y", -1, "-l", 40), data["orders"]))
    list(pool.map(lambda o: pdf(o, o, "-f", 1, "-l", 1, "-scale-to-y", 1500, "-scale-to-x", -1, "-singlefile"), ("karnataka_2025-04", "maharashtra_2025-01")))
sharp("delhi_2025-04", 1, "d25")
sharp("delhi_2024-10", 2, "d24")
for f in (ROOT / "data/altered").glob("*.jpg"):
    im = cv2.imread(str(f))
    save(f"alt/{f.name}", cv2.resize(im, (420, round(420 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA))
save("d21.jpg", cv2.resize(cv2.imread(str(ROOT / "data/altered/delhi_2021-04_p2_3.jpg")), None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4))
save("six.png", cv2.resize(cv2.imread(str(ROOT / "data/pages/delhi_2021-04_p2.jpg"), 0)[473:503, 1028:1050], None, fx=8, fy=8, interpolation=cv2.INTER_LANCZOS4))
for name, files in (("pages", sorted(x.name for x in (B / "pg").iterdir())), ("altered", sorted(x.name for x in (B / "alt").iterdir())), ("odd", ["karnataka_2025-04.jpg", "maharashtra_2025-01.jpg"])):
    (B / f"{name}.json").write_text(json.dumps(files))
run("node", HERE / "phones.js", B / "sh")
run("npm", "pack", "--silent", "three@0.188.0", cwd=B, stdout=subprocess.DEVNULL)
for t in B.glob("three-*.tgz"):
    run("tar", "xzf", t, "-C", B, "--strip-components=2", "package/build/three.module.js", "package/build/three.core.js")
    t.unlink()
print(len(list((B / "pg").iterdir())), "pages of", len(data["orders"]), "orders")
