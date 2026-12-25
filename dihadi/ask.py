"""Understand a worker's question, in Hindi, Hinglish, English, Bengali, Punjabi, Odia or Assamese, without guessing.

Anything not said stays None, and the app asks for it. Job words are matched to a skill class
from the job lists that orders themselves print (Chandigarh, Sikkim), and the answer says so.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from unicodedata import normalize

from .languages import words

STATES = {
    "Delhi": "delhi|dilli|new delhi|दिल्ली|nct",
    "Chandigarh": "chandigarh|चंडीगढ़|चंडीगढ",
    "Odisha": "odisha|orissa|bhubaneswar|cuttack|ओडिशा|उड़ीसा|भुवनेश्वर",
    "Assam": "assam|guwahati|असम|गुवाहाटी",
    "Mizoram": "mizoram|aizawl|मिजोरम|मिज़ोरम|आइजोल",
    "Nagaland": "nagaland|kohima|dimapur|नागालैंड|कोहिमा",
    "Sikkim": "sikkim|gangtok|सिक्किम|गंगटोक",
    "Andaman and Nicobar Islands": "andaman|nicobar|port blair|sri vijaya puram|अंडमान|निकोबार|पोर्ट ब्लेयर",
    "Punjab": "punjab|ludhiana|amritsar|jalandhar|mohali|पंजाब|लुधियाना|अमृतसर|जालंधर|मोहाली|पटियाला|बठिंडा",
    "Haryana": "haryana|gurgaon|gurugram|faridabad|panipat|हरियाणा|गुड़गांव|गुरुग्राम|फरीदाबाद|पानीपत|सोनीपत|मानेसर",
    "Uttar Pradesh": "uttar pradesh|up|noida|lucknow|kanpur|ghaziabad|agra|varanasi|उत्तर प्रदेश|यूपी|नोएडा|लखनऊ|कानपुर|गाजियाबाद",
    "Bihar": "bihar|patna|बिहार|पटना",
    "Rajasthan": "rajasthan|jaipur|jodhpur|kota|राजस्थान|जयपुर",
    "Madhya Pradesh": "madhya pradesh|mp|bhopal|indore|मध्य प्रदेश|भोपाल|इंदौर",
    "Maharashtra": "maharashtra|mumbai|pune|nagpur|महाराष्ट्र|मुंबई|पुणे",
    "Gujarat": "gujarat|surat|ahmedabad|vadodara|rajkot|गुजरात|सूरत|अहमदाबाद",
    "Karnataka": "karnataka|bengaluru|bangalore|mysuru|कर्नाटक|बेंगलुरु|बैंगलोर",
    "Tamil Nadu": "tamil nadu|tamilnadu|chennai|coimbatore|tiruppur|तमिलनाडु|चेन्नई",
    "Kerala": "kerala|kochi|thiruvananthapuram|केरल|कोच्चि",
    "Telangana": "telangana|hyderabad|तेलंगाना|हैदराबाद",
    "Andhra Pradesh": "andhra|vijayawada|visakhapatnam|vizag|आंध्र|विजयवाड़ा",
    "West Bengal": "west bengal|bengal|kolkata|howrah|बंगाल|कोलकाता",
    "Jharkhand": "jharkhand|ranchi|jamshedpur|dhanbad|झारखंड|रांची",
    "Chhattisgarh": "chhattisgarh|chattisgarh|raipur|छत्तीसगढ़|रायपुर",
    "Uttarakhand": "uttarakhand|dehradun|haridwar|उत्तराखंड|देहरादून",
    "Himachal Pradesh": "himachal|shimla|हिमाचल|शिमला",
    "Jammu and Kashmir": "jammu|kashmir|srinagar|जम्मू|कश्मीर|श्रीनगर",
    "Ladakh": "ladakh|leh|लद्दाख|लेह",
    "Goa": "goa|panaji|गोवा|पणजी",
    "Tripura": "tripura|agartala|त्रिपुरा|अगरतला",
    "Manipur": "manipur|imphal|मणिपुर|इंफाल",
    "Meghalaya": "meghalaya|shillong|मेघालय|शिलांग",
    "Arunachal Pradesh": "arunachal|itanagar|अरुणाचल|ईटानगर",
    "Puducherry": "puducherry|pondicherry|पुडुचेरी",
    "Dadra and Nagar Haveli and Daman and Diu": "daman|silvassa|dadra|दमन|सिलवासा",
    "Lakshadweep": "lakshadweep|लक्षद्वीप",
}

# Work under the central government has its own rates, whatever the state.
CENTRAL = r"central gov\w*|central sphere|kendra? sarkar\w*|के[ंन्]+द्र सरकार|के[ंन्]+द्रीय|सेंट्रल गवर्नमेंट"
MAYBE_CENTRAL = r"railways?|airport|major port|dock|mines?|coal ?field|रेलवे|एयरपोर्ट|हवाई अड्ड\w*|बंदरगाह|खदान|कोयला खान"
# The annexure to the central orders puts these cities in area A.
AREA_A = ("ahmedabad|bengaluru|bangalore|delhi|dilli|mumbai|kolkata|hyderabad|kanpur|chennai|nagpur|lucknow|pune|faridabad|ghaziabad|noida|secunderabad|gurgaon|gurugram|"
          "अहमदाबाद|बेंगलुरु|बैंगलोर|दिल्ली|मुंबई|कोलकाता|हैदराबाद|कानपुर|चेन्नई|नागपुर|लखनऊ|पुणे|फरीदाबाद|गाजियाबाद|नोएडा|सिकंदराबाद|गुड़गांव|गुरुग्राम")
WORK = [("construction", r"construction|site|building|road|निर्माण|साइट|सड़क|बिल्डिंग|इमारत"), ("agriculture", r"agricultur\w*|farm\w*|khet\w*|खेत\w*|खेती|कृषि")]

# (class, words that name it outright)
CLASSES = [
    ("highly skilled", r"highly[ -]?skilled|अति[ -]?कुशल|अत्यधिक कुशल|उच्च कुशल|हाईली स्किल्ड"),
    ("semi-skilled", r"semi[ -]?skilled|अर्ध[ -]?कुशल|अर्द्ध[ -]?कुशल|सेमी[ -]?स्किल्ड|ardh[ -]?kushal"),
    ("unskilled", r"un[ -]?skilled|अकुशल|अ-कुशल|अनस्किल्ड|akushal"),
    ("non-matriculate", r"non[ -]?matric\w*|दसवीं से कम|दसवीं फेल|दसवीं पास नहीं|नॉन[ -]?मैट्रिक"),
    ("matriculate", r"matriculate|दसवीं पास|10th pass|मैट्रिक"),
    ("graduate", r"graduate|स्नातक|ग्रेजुएट"),
    ("skilled", r"skilled|कुशल|स्किल्ड|\bkushal"),
]

# Job words. The class is the one both job lists give, or the lower one where they differ.
JOBS = [  # looked for from the last to the first, so that an assistant electrician is not taken for an electrician
    ("unskilled", "mazdoor|majdoor|mazdur|majdur|labour|labourer|laborer|beldar|coolie|khalasi|sweeper|safai|cleaner|chowkidar|watchman|peon|mali|gardener|loader|packer|"
                  "मज़दूर|मजदूर|मज़दूरी|मजदूरी|लेबर|बेलदार|कुली|खलासी|सफाई|सफ़ाई|झाड़ू|चौकीदार|चपरासी|माली|दिहाड़ीदार|पल्लेदार|हम्माल|ईंट ढो"),
    ("skilled", "mason|raj ?mistri|rajmistri|electrician|carpenter|welder|painter|plumber|driver|turner|राजमिस्त्री|राज मिस्त्री|मिस्त्री|बिजली मिस्त्री|इलेक्ट्रीशियन|बढ़ई|वेल्डर|पेंटर|प्लंबर|प्लम्बर|ड्राइवर"),
    ("semi-skilled", "assistant electrician|assistant fitter|assistant welder|gate ?keeper|sales ?man|store ?keeper|सेल्समैन|सहायक मिस्त्री"),
    ("unskilled", "helper|हेल्पर"),  # a mason's helper is a helper
]

MONTHS = {
    1: "jan|january|जनवरी", 2: "feb|february|फरवरी|फ़रवरी", 3: "mar|march|मार्च", 4: "apr|april|अप्रैल", 5: "may|मई", 6: "june?|जून",
    7: "july?|जुलाई", 8: "aug|august|अगस्त", 9: "sept?|september|सितंबर|सितम्बर", 10: "oct|october|अक्टूबर|अक्तूबर", 11: "nov|november|नवंबर|नवम्बर", 12: "dec|december|दिसंबर|दिसम्बर",
}
_MONTHLY = r"month|monthly|महीन|माह|मासिक|mahin|salary|तनख्वाह|तनख़्वाह|वेतन|पगार|per month|p\.?m\b"
_DAILY = r"day|daily|दिन|रोज|रोज़|दिहाड़ी|दिहाडी|दैनिक|\bdin\b|\broz|dihadi"
_MONEY = r"rs\b|rupa?y?e+s?|रु|रुप"

# The same lists, with the other languages' words. Letters are put in one form, since a phone may send either.
_nfc = lambda s: normalize("NFC", s)
_more = lambda known, kind: _nfc("|".join(x for x in (known, words(kind)) if x))
STATES = {s: _more(w, s) for s, w in STATES.items()}
CLASSES = [(c, _more(w, c)) for c, w in CLASSES]
JOBS = [(c, _more(w, "helper" if w.startswith("helper") else f"job {c}")) for c, w in JOBS]
_skilled = dict(JOBS)["skilled"]  # the assistant of any skilled worker is semi-skilled
JOBS = [(c, w + _nfc(f"|(?:assistant|सहायक|সহকারী|সহকাৰী|ਸਹਾਇਕ|ਅਸਿਸਟੈਂਟ|ସହକାରୀ)[ -](?:{_skilled})") if c == "semi-skilled" else w) for c, w in JOBS]
MONTHS = {n: _more(w, f"month {n}") for n, w in MONTHS.items()}
CENTRAL, MAYBE_CENTRAL, AREA_A = _more(CENTRAL, "central"), _more(MAYBE_CENTRAL, "maybe"), _more(AREA_A, "area a")
WORK = [(k, _more(w, k)) for k, w in WORK]
_MONTHLY, _DAILY, _MONEY = _more(_MONTHLY, "monthly"), _more(_DAILY, "daily"), _more(_MONEY, "money")

_IN_MONTH = f"(?:{'|'.join(MONTHS.values())})(?:\\s+20\\d\\d)?\\s*(?:{_MONTHLY})"  # "in the month of March" says when, not how the pay is counted
_DIGITS = str.maketrans("०१२३४५६७८९০১২৩৪৫৬৭৮৯੦੧੨੩੪੫੬੭੮੯୦୧୨୩୪୫୬୭୮୯", "0123456789" * 4, "\u200c\u200d")
_IN = r"\w\u0900-\u0963\u0966-\u0B7F"  # letters and signs of these scripts, but not the full stop between them
_B, _E = f"(?<![{_IN}])", f"(?![{_IN}])"

SCRIPTS = [("as", "[ৰৱ]"), ("bn", "[\u0980-\u09FF]"), ("pa", "[\u0A00-\u0A7F]"), ("or", "[\u0B00-\u0B7F]"), ("hi", "[\u0900-\u0963]")]


@dataclass
class Ask:
    text: str
    state: str | None = None
    category: str | None = None
    job: str | None = None  # the word the class was inferred from, when it was not named
    paid: float | None = None
    period: str = "day"
    on: dt.date | None = None
    lang: str = "hi"
    zone: str | None = None
    scope: str | None = None  # the kind of work or workplace, when the order has more than one rate
    label: str | None = None  # the exact row, once chosen
    maybe_central: str | None = None


def _find(words: str, t: str):
    return re.search(_B + "(?:" + words + ")" + _E, t, re.I)


def understand(text: str, today: dt.date | None = None) -> Ask:
    t = _nfc(text).translate(_DIGITS)
    a = Ask(text, on=today)
    a.lang = next((k for k, r in SCRIPTS if re.search(r, t)), None) or ("hi" if _find("kya|mein|hai|milta|milte|roz|rupaye|dihadi|mujhe|kitn[aie]", t) else "en")
    hits = [(m.start(), -len(m[0]), s) for s, w in STATES.items() if (m := _find(w, t)) and not (m[0].lower() == "up" and "UP" not in t)]
    names = {s for _, _, s in hits}
    if len(names) == 1:
        a.state = names.pop()
    elif names:
        a.state = min(hits)[2]
    if _find(CENTRAL, t):
        a.state = "Central"
        a.zone = "Area A" if _find(AREA_A, t) else None
        a.scope = next((s for s, w in WORK if _find(w, t)), None)
    elif m := _find(MAYBE_CENTRAL, t):
        a.maybe_central = m[0]
    if m := re.search(r"\b(zone|area)[ -]?([a-d])\b", t, re.I):
        a.zone = f"{m[1].title()} {m[2].upper()}"
    for cls, w in CLASSES:
        if _find(w, t):
            a.category = cls
            break
    else:
        # A named trade wins over 'majdoori', which is also just the word for wages.
        for cls, w in reversed(JOBS):
            m = _find(w, t)
            if m and (m[0] not in (_nfc("मज़दूरी"), "मजदूरी") or re.search(re.escape(m[0]) + r" (?:का काम|कर)", t)):
                a.category, a.job = cls, m[0]
                break
    a.on = _when(t, today)
    a.paid, a.period = _pay(t)
    return a


def _when(t: str, today: dt.date | None) -> dt.date | None:
    m = re.search(r"\b(\d{1,2})[./-](\d{1,2})[./-](20\d\d)\b", t)
    if m:
        try:
            return dt.date(int(m[3]), int(m[2]), int(m[1]))
        except ValueError:
            return today
    y = re.search(r"(?<!\d)(20[12]\d)(?!\d)", t)
    if not y:
        return today
    for n, w in MONTHS.items():
        if _find(w, t):
            d = re.search(r"(?<!\d)([0-3]?\d)(?:st|nd|rd|th)?\s*(?:" + w + ")", t, re.I)
            try:
                return dt.date(int(y[1]), n, int(d[1]) if d and 1 <= int(d[1]) <= 31 else 28)
            except ValueError:
                return dt.date(int(y[1]), n, 28)
    return dt.date(int(y[1]), 12, 31)


def _pay(t: str) -> tuple[float | None, str]:
    s = re.sub(_IN_MONTH, " ", re.sub(r"\b\d{1,2}[./-]\d{1,2}[./-]20\d\d\b", " ", t), flags=re.I)
    nums = [(m.start(), float(m[0].replace(",", ""))) for m in re.finditer(r"(?<![\d.])\d[\d,]*(?:\.\d+)?", s)]
    money = [(p, v) for p, v in nums if re.search(r"(₹|rs\.?|रु\.?|रुपए?|inr|ਰੁ\.?|ਰੁਪਏ|টাকা|টকা|ଟଙ୍କା)\s*$", s[max(0, p - 8):p], re.I) or re.match(r"[\d,.]*\s*(/-|₹|" + _MONEY + ")", s[p:], re.I)]
    pick = money or [(p, v) for p, v in nums if 80 <= v <= 60000 and not 2010 <= v <= 2035]
    if not pick:
        return None, "month" if re.search(_MONTHLY, s, re.I) and not re.search(_DAILY, s, re.I) else "day"
    p, v = pick[0]
    if v >= 4000:  # no order prints this for a day
        return v, "month"
    near = s[max(0, p - 25):p + 40]
    if re.search(_DAILY, near, re.I):
        return v, "day"
    if re.search(_MONTHLY, near, re.I):
        return v, "month"
    return v, "month" if re.search(_MONTHLY, s, re.I) and not re.search(_DAILY, s, re.I) else "day"
