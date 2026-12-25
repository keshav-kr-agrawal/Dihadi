"""Orders in Hindi. The words that matter in a wage table are put into English, and the same rules read both.

Spellings vary from order to order (अर्द्धकुशल, अर्धकुशल, अर्द्वकुशल), so words are matched loosely.
"""
from __future__ import annotations

import re

_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_NUKTA = str.maketrans({"\u093c": None, "\u200d": None, "\u200c": None, "ँ": "ं", "।": "."})
_HALF = r"[अआ](?:र्?|द)[दध््वध्र]*"  # अर्द्ध, अर्ध, अद्ध, अर्द्व
_WAGE = r"(?:वेतन|मजदूरी|मजूरी|मजदुरी)"
_GAP = r"[\s\-–:]*"
WORDS = [(re.compile(a), f" {b} ") for a, b in (
    # who
    (rf"{_HALF}{_GAP}कुशल|अधे{_GAP}कुशल|अवै{_GAP}कुशल|अर्[\u0915-\u0939\u094d]{{1,3}}{_GAP}कुशल", "semi-skilled"),
    (rf"(?:अति|उच्च|अत्यधिक|उच्चतर){_GAP}कुशल", "highly skilled"),
    (rf"अकुशल|अ{_GAP}कुशल", "unskilled"),
    (r"(?<![\u0900-\u097f])कुशल", "skilled"),  # with letters in front it is some other class: better none than a wrong one
    (r"मैट्रि?क(?:ुलेट)?\s*(?:से\s*कम|पास\s*नहीं)|गैर\s*मैट्रिक", "non matriculate"),
    (r"मैट्रि?क\w*", "matriculate"),
    (r"स्नातक", "graduate"),
    (r"लिपिक\w*(?:\s*वर्गीय)?", "clerical"),
    (r"\(\s*ए\s*\)", "(a)"), (r"\(\s*बी\s*\)", "(b)"),
    # what the figure is
    (rf"परिवर्त\S*\s*म\S*गाई\s*भत्त\S*|म\S*गाई\s*भत्त\S*|वी\.?\s*डी\.?\s*ए\.?", "dearness allowance"),
    (r"विशेष\s*भत्त\S*", "special allowance"),
    (rf"मूल\s*(?:न्यूनतम\s*)?{_WAGE}|मूल\s*दर\S*|आधारभूत\s*{_WAGE}", "basic wage"),
    (rf"कुल\s*{_WAGE}|कुल\s*योग|कुल|योग", "total wage"),
    (rf"न्यूनतम\s*{_WAGE}|{_WAGE}", "minimum wage"),
    (r"(?:प्रति|पत्ति|पति)\s*माह|मासिक|प्रति\s*महीना", "per month"),
    (r"(?:प्रति|पत्ति|पति)\s*दिन|प्रति\s*दिवस|दैनिक", "per day"),
    (r"प्रति\s*घंटा|घंटेवार", "per hour"),
    (r"दर(?:ें|ों|े)?(?=\W|$)", "rate"),
    (r"रा[उऊ]ं?ड\s*अप(?:\s*कर)?|पूर्णांकित", "rounded"),
    (r"सूचकांक|बिन्दु|बिंदु|अंक", "index"),
    (r"क्र(?:म|मां?क|\.|0|०)?\s*(?:सं(?:ख्या|0|०|\.)?)?(?=\W|$)|क्रमॉक|क्रमाक", "s no"),
    (r"अधिसूचना", "notification"),
    # where
    (r"(?:जोन|ज़ोन)\W{0,4}अ(?=\W|$)", "zone A"), (r"(?:जोन|ज़ोन)\W{0,4}ब(?=\W|$)", "zone B"), (r"(?:जोन|ज़ोन)\W{0,4}स(?=\W|$)", "zone C"),
    (r"(?:जोन|ज़ोन)", "zone"),
    (r"([A-D])\W{0,4}श्रेणी\s*(?:के|का)?\s*क्षेत्र", r"area \1"),
    (r"क्षेत्र", "area"),
)]
_D = r"\d{1,2}\s*[./\-]\s*\d{1,2}\s*[./\-]\s*\d{2,4}"
_MONTH = {"जनवरी": "January", "फरवरी": "February", "मार्च": "March", "अप्रैल": "April", "मई": "May", "जून": "June", "जुलाई": "July",
          "अगस्त": "August", "सितम्बर": "September", "सितंबर": "September", "अक्टूबर": "October", "अक्तूबर": "October", "नवम्बर": "November",
          "नवंबर": "November", "दिसम्बर": "December", "दिसंबर": "December"}


_PUNJABI = [(re.compile(a), b) for a, b in ((rf"({_D})\s*ਤੋਂ", r"with effect from \1"), ("ਮਾਸਿਕ|ਮਹੀਨਾਵਾਰ", "monthly"), ("ਰੋਜ਼ਾਨਾ|ਰੋਜ਼ਾਨਾ", "daily"), (r"ਪ੍ਰਤੀ\s*ਘੰਟਾ", "per hour"))]


def is_hindi(text: str) -> bool:
    return bool(re.search(r"[\u0904-\u0939]", text))


def is_marathi(text: str) -> bool:
    """Marathi is written in the letters of Hindi. ळ and these small words give it away."""
    return len(re.findall(r"ळ|(?<![\u0900-\u097f])(?:आणि|आहे|आहेत|नुसार|येत|असलेल्या|पासून)(?![\u0900-\u097f])", text)) > 2


def english(text: str) -> str:
    """The wage words of a heading or a row label in English. Anything else is left as printed."""
    if re.search(r"[\u0a05-\u0a39]", text):
        for pat, e in _PUNJABI:
            text = pat.sub(e, text)
    if not is_hindi(text):
        return text
    t = text.translate(_DIGITS).translate(_NUKTA)
    for m, e in _MONTH.items():
        t = t.replace(m.translate(_NUKTA), e)
    # '... से 31.03.2027 तक': the date a rate ends is never the date it starts
    t = re.sub(rf"(?<=से)(\s*(?:दिनांक\W*)?)(?:{_D}|\d{{1,2}}\s*[A-Z][a-z]+,?\s*\d{{4}})(?=\s*तक)", r"\1", t)
    # '01.10.2025 से ... लागू / प्रभावी / देय / तक': the date a rate starts from
    t = re.sub(rf"({_D}|\d{{1,2}}\s*[A-Z][a-z]+,?\s*\d{{4}})\s*(?:की\s*तिथि\s*)?से(?=[^\u0900-\u097f]|$)", r" with effect from \1 ", t)
    t = re.sub(rf"({_D})\s*ते\s*(?:दि\S*\s*)?{_D}", r" with effect from \1 ", t)  # Marathi: '01.07.2023 ते दि. 31.12.2023'
    for pat, e in WORDS:
        t = pat.sub(e, t)
    return re.sub(r"[ \t]+", " ", t).strip()
