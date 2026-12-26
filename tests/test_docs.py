"""The numbers in the README, the page of results and the write-up are the ones the recorded results give."""
import html
import json
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8") + (ROOT / "docs/results.md").read_text(encoding="utf-8")
WRITEUP = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", (ROOT / "docs/writeup.html").read_text(encoding="utf-8"))))
SETS = "english", "hindi", "new_layout", "next_issue", "third", "known_again", "fourth", "fifth", "fifth-known"
res = lambda f: json.loads((ROOT / f"results/{f}.json").read_text(encoding="utf-8"))  # noqa: E731
pct = lambda a, b: f"{100 * a / b:.1f}%"  # noqa: E731


def blind(tail):
    rs = [r for s in SETS for r in res(f"unseen_blind_{s}{tail}").values()]
    return {k: sum(r[k] for r in rs) for k in ("figures", "on_page", "in_its_row", "rows", "wrong_wage")}


def claims():
    p, d, q = blind(""), blind("_docling"), blind("_qwen")
    both = lambda s: (s, "both")  # noqa: E731
    yield f"| {pct(p['on_page'], p['figures'])} | {pct(d['on_page'], d['figures'])} | {pct(q['on_page'], q['figures'])} |", "readme"
    yield f"| {pct(p['in_its_row'], p['figures'])} | {pct(d['in_its_row'], d['figures'])} | {pct(q['in_its_row'], q['figures'])} |", "readme"
    yield "| " + " | ".join(f"{r['wrong_wage']} of {r['rows']} ({pct(r['wrong_wage'], r['rows'])})" for r in (p, d, q)) + " |", "readme"
    for r in (p, d):
        yield f"{r['wrong_wage']} of {r['rows']}", "writeup"
        yield pct(r["in_its_row"], r["figures"]), "writeup"
    yield both(f"{q['wrong_wage']} of {q['rows']}")

    look = res("second_look")
    tail = ", Marathi left out"
    left = {}
    for t in ("", tail):
        s = look["Whole page" + t]
        wrong, right = (sum(v for k, v in s.items() if k.startswith(w)) for w in ("wrong", "right"))
        held, lost = s["wrong, held back"], s["right, held back"]
        given, passed = wrong + right - held - lost, wrong - held
        d = look["Docling reads the same wage for the same class" + t]
        kept = d["right"] - d["right ones held back"]
        left[t] = pct(wrong, wrong + right), pct(passed, given), pct(d["wrong"], d["given"])
        if not t:
            h = [look["held to everything: " + w] for w in ("Every wage", "Patram asked again", "Docling must agree")]
            yield f"one wage in four was the wrong amount for the worker ({left[t][0]})", "writeup"
            yield f"| {wrong + right} | {wrong} ({left[t][0]}) | {right} of {right} | {h[0]['all right']} |", "readme"
            one = look["held to everything: Docling must agree, one wage to a description"]
            yield f"of the {sum(one.values())} it then gives, {one['all right']} are right in everything ({100 * one['all right'] / sum(one.values()):.0f}%)", "readme"
            yield f"--w:{h[2]['all right']}", "bars"
            yield f"--w:{kept - h[2]['all right']}", "bars"
            yield f"--w:{right - lost - h[1]['all right']}", "bars"
            yield f"--w:{right - h[0]['all right']}", "bars"
            yield f"down to {left[t][2]}", "writeup"
            yield f"kept {kept} of the {right} right ones", "writeup"
            yield f"| {given} | {passed} ({left[t][1]}) | {right - lost} of {right} | {h[1]['all right']} |", "readme"
            yield f"| {d['given']} | **{d['wrong']} ({left[t][2]})** | {kept} of {right} | {h[2]['all right']} |", "readme"
            yield f"Right in everything: {h[0]['all right']} of {wrong + right} with no check, {h[1]['all right']} of {given} when Patram is asked again, {h[2]['all right']} of {d['given']} when", "readme"
            yield f"are right in those too ({100 * h[2]['all right'] / d['given']:.0f}%), {h[2]['named wrongly']} name one wrongly and {h[2]['not named']} leave one out", "writeup"
            yield f"left {left[t][1]} wrong and kept {right - lost}", "writeup"
            yield f"Patram let {passed} wrong amounts through, Docling {d['wrong']}", "writeup"
            yield f"Held back {held} of {wrong} wrong wages, and also {lost} of {right} right ones. Of the {given} left, {passed} are wrong", "readme"
            yield f"{d['given']} given, {d['wrong']} wrong, {kept} of {right} right ones kept", "readme"
        else:
            yield f"{held} of {wrong} and {lost} of {right} held back, {passed} of {given} left are wrong", "readme"
            yield f"Without Marathi {d['given']}, {d['wrong']} and {kept} of {right}", "readme"
            yield f"{left[t][0]} were wrong with no check, {left[t][1]} when Patram was asked again and {left[t][2]} with Docling", "readme"
            yield f"shares are {left[t][0]}, {left[t][1]} and {left[t][2]}", "readme"
            yield f"{left[t][0]} were wrong, then {left[t][1]} and {left[t][2]}", "writeup"

    t = res("text_layer")["The five blind tests"]["both kinds of scan, no Marathi"]
    yield both(f"{t['figures']:,} figures")
    for who in ("Patram 1.5", "Docling", "Qwen3-VL 8B", "Tesseract"):
        yield both(pct(t[who], t["figures"]))
    w = res("qwen_prompts")
    ours, own, patram = (pct(v, w["figures"]) for v in w["read"].values())
    yield f"{own} read, against {ours} with our prompt and {patram} for Patram", "readme"
    yield f"({own} against {ours}, on {w['pages']} pages)", "writeup"
    layers = res("text_layer").values()
    typed, every = (sum(x[k]["pages"] for x in layers) for k in ("typed pages", "all"))
    yield f"Of the {every} labelled pages with figures, {every - typed} are scans and {typed} were typed", "readme"
    known, new = (res(f"unseen_blind_{x}") for x in ("fifth-known", "fifth"))
    for x in (known, new):
        x, = x.values()
        yield both(pct(x["in_its_row"], x["figures"]))
        yield both(f"{x['wrong_wage']} of {x['rows']}")
    strips = [v for f in ("pieces", "pieces_fifth") for who in ("Patram 1.5",) for k, v in res(f)[who].items() if k.startswith(("maharashtra_2023-07", "maharashtra_2026-07"))]
    n, whole, cut = (sum(v[k] for v in strips) for k in ("figures", "whole", "strips"))
    yield f"Marathi, {n} figures: Patram {whole}, in strips {cut}", "readme"
    yield f"{whole} of {n} on the four Marathi ones", "writeup"

    x = res("direct")
    first = lambda s: (re.findall(r"\d[\d,]*(?:\.\d+)?", s) or ["-1"])[0].replace(",", "")  # noqa: E731
    rate = lambda k: sum(r["want"] != "nf" and float(first(r[k])) == float(r["want"].split()[2]) for r in x)  # noqa: E731
    n = sum(r["want"] != "nf" for r in x)
    yield f"{n} questions | {rate('firm')} right rates, or {rate('patram')} when it may decline; Dihadi {n}", "readme"
    yield f"{n} questions, it gave the right rate on {rate('firm')}, or {rate('patram')} when", "writeup"

    x = res("search")
    (m1, m2, _), (e1, e2, _) = x["ways"]["Matching words"], x["ways"]["Param 2 Embedding"]
    yield f"all {x['questions']} questions, right order first | matching words {m2}, Param 2 Embedding {e2}, Dihadi {x['dihadi'][0]}", "readme"

    f = res("find_page")
    yield both(f"{100 * f['Patram 1.5']['first']:.1f}% on Patram's text, {100 * f['Docling']['first']:.1f}% on Docling's and {100 * f['Tesseract']['first']:.1f}% on Tesseract's")
    yield both(pct(f["answers, page found by Patram 1.5"]["right"], 500))
    yield pct(f["answers, the right page given"]["right"], 500), "readme"

    r = res("readers_500")
    ours, theirs = (r["right"][f"From {w}'s reading"] / 5 for w in ("Patram", "Docling"))
    yield f"{ours:.1f}% | {theirs:.1f}%", "readme"
    yield f"{r['gain']} on 500 (+{r['interval'][0]} to +{r['interval'][1]})", "writeup"

    a = res("asked_blind")
    k = {w: sum(v[w] for v in a.values()) for w in ("understood", "asked for a detail", "misread")}
    yield f"understood {k['understood']}, asked for a missing detail in {k['asked for a detail']} and misread {k['misread']}", "both"
    hard = [line.split("\t") for line in (ROOT / "data/questions/hard.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    wrong = [sum(q[0] == n and q[4] == "wrong" for q in hard) for n in "123"]
    yield f"wrong or falsely comforting in {sum(wrong)} (rounds: {', '.join(f'{x} of {sum(q[0] == n for q in hard)}' for n, x in zip('123', wrong))})", "readme"
    yield f"wrong or falsely comforting in {sum(wrong)} ({100 * sum(wrong) / len(hard):.0f}%)", "readme"
    yield f"Of {len(hard)} made hard on purpose (piece pay, money handed back, wages owed), {sum(wrong)} first answers were wrong", "writeup"
    w, d = res("ways"), res("ways_docling")
    share = lambda x, k, of: f"{100 * x[k][of] / x[k]['total' if of == 'in_its_row' else 'printed']:.1f}"  # noqa: E731
    for size, side in (("1000", "writeup"), ("700", "both")):
        k = f"Small copy, {size} px"
        yield f"{share(d, k, 'on_the_page')} / {share(d, k, 'in_its_row')}%", "writeup"
        yield f"{share(w, k, 'on_the_page').replace('100.0', '100')} / {share(w, k, 'in_its_row')}%", "writeup"
        if side == "both":
            yield f"Patram {share(w, k, 'on_the_page')}%, {share(w, k, 'in_its_row')}%; Docling {share(d, k, 'on_the_page')}%, {share(d, k, 'in_its_row')}%", "readme"
    p, k = res("altered_pages"), res("altered_pages_docling")
    yield f"exactly as printed each time ({p['read as altered']}, Docling {k['read as altered']})", "writeup"
    yield f"misread {k['misread']} of the 44 figures and {k['row not read']} more could not be placed", "readme"
    m = res("marks")
    yield f"{m['marked']} marked", "readme"
    yield f"all {m['marked']} marked cells hold the figure given, checked {m['by_ocr']} by a second program and {m['by_eye']} by eye", "writeup"


@pytest.mark.parametrize("text,where", list(claims()))
def test_the_numbers_are_those_of_the_results(text, where):
    if where == "bars":  # the lengths in the write-up's chart
        assert text + '"' in (ROOT / "docs/writeup.html").read_text(encoding="utf-8")
        return
    if where != "writeup":
        assert text in README
    if where != "readme":
        assert text in WRITEUP
