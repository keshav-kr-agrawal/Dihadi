"""From a question and the rates that were read, to an answer that carries its proof.

The words never say 'illegal'. They say the pay is below the rate printed on this order, which
is all the page can show.
"""
from __future__ import annotations

import datetime as dt
import json
from dataclasses import asdict, dataclass, field

from . import checks
from .ask import Ask, town_of, understand
from .pages import ORDERS
from .rates import Rate


PLACES = json.loads((ORDERS / "places.json").read_text(encoding="utf-8"))  # which orders have ended, and which area a town is in


@dataclass
class Order:
    id: str
    state: str
    title: str
    signed: str
    url: str
    rates: list[tuple[int, Rate]] = field(default_factory=list)  # (page, rate)
    names: dict = field(default_factory=dict)  # Hindi for the places and kinds of work its rates depend on
    no_farm: bool = False  # farm work has rates of its own in this state, on an order Dihadi has not read


@dataclass
class Answer:
    status: str  # below | meets | ended | rate | need | not_found | doubtful
    say: str
    say_en: str
    ask: dict
    order: str | None = None
    page: int | None = None
    kind: str | None = None  # which printed cell is marked: day, or month when only that is printed
    rate: dict | None = None
    short_by: float | None = None
    need: list[str] = field(default_factory=list)
    options: list[dict] = field(default_factory=list)  # what to choose from, with the rate each one has
    checks: list[dict] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def json(self) -> dict:
        return asdict(self)


HI_CLASS = {"unskilled": "अकुशल", "semi-skilled": "अर्ध-कुशल", "skilled": "कुशल", "highly skilled": "अति-कुशल",
            "non-matriculate": "दसवीं से कम", "matriculate": "दसवीं पास", "graduate": "स्नातक"}
HI_MONTH = "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()
HI_STATE = {"Delhi": "दिल्ली", "Chandigarh": "चंडीगढ़", "Odisha": "ओडिशा", "Assam": "असम", "Mizoram": "मिज़ोरम", "Nagaland": "नागालैंड", "Sikkim": "सिक्किम",
            "Andaman and Nicobar Islands": "अंडमान और निकोबार", "Punjab": "पंजाब", "Haryana": "हरियाणा", "Uttar Pradesh": "उत्तर प्रदेश", "Bihar": "बिहार", "Rajasthan": "राजस्थान",
            "Madhya Pradesh": "मध्य प्रदेश", "Maharashtra": "महाराष्ट्र", "Gujarat": "गुजरात", "Karnataka": "कर्नाटक", "Tamil Nadu": "तमिलनाडु", "Kerala": "केरल", "Telangana": "तेलंगाना",
            "Andhra Pradesh": "आंध्र प्रदेश", "West Bengal": "पश्चिम बंगाल", "Jharkhand": "झारखंड", "Chhattisgarh": "छत्तीसगढ़", "Uttarakhand": "उत्तराखंड", "Himachal Pradesh": "हिमाचल प्रदेश",
            "Jammu and Kashmir": "जम्मू-कश्मीर", "Ladakh": "लद्दाख", "Goa": "गोवा", "Tripura": "त्रिपुरा", "Manipur": "मणिपुर", "Meghalaya": "मेघालय", "Arunachal Pradesh": "अरुणाचल प्रदेश",
            "Puducherry": "पुडुचेरी", "Dadra and Nagar Haveli and Daman and Diu": "दादरा-नगर हवेली और दमन-दीव", "Lakshadweep": "लक्षद्वीप", "Central": "केंद्र सरकार"}


def rs(v: float) -> str:
    """₹18,456 with Indian grouping."""
    whole, frac = f"{v:.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        whole = ",".join([head] * bool(head) + parts + [tail])
    return "₹" + whole + ("" if frac == "00" else "." + frac)


def _hi_date(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {HI_MONTH[d.month - 1]} {d.year}"


def _en_date(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {d:%B %Y}"


class Book:
    """Every order that was read, ready to answer from."""

    def __init__(self, orders: list[Order]):
        self.orders = orders
        self.rows = [(o, p, r) for o in orders for p, r in o.rates if r.effective]

    @property
    def states(self) -> list[str]:
        return sorted({o.state for o, _, r in self.rows})

    def find(self, state: str, category: str, on: dt.date, farm: bool = False) -> list[tuple[Order, int, Rate]]:
        """Rows of the newest order in force on that day, for the class asked about."""
        category = PLACES["classes"].get(state, {}).get(category, category)
        rows = [x for x in self.rows if x[0].state == state and x[2].effective <= on.isoformat() and (x[2].day or x[2].month)]
        rows = [x for x in rows if x[2].category == category or x[2].category.rsplit(" ", 1)[0] == category and x[2].category.split()[-1] in ("i", "ii", "a", "b")]
        if farm:  # the last order that covers farm work, if a newer one leaves it out
            rows = [x for x in rows if not x[0].no_farm] or rows
        if not rows:
            return []
        newest = max(x[2].effective for x in rows)
        rows = [x for x in rows if x[2].effective == newest]
        # A later order often reprints the old rate beside the new one. Cite the order that set it.
        own = [x for x in rows if x[2].effective == max(r.effective for _, r in x[0].rates if r.effective)]
        return own or rows

    def verify(self, order: Order, page: int, rate: Rate) -> list[checks.Check]:
        mates = [r for o, p, r in self.rows if o.id == order.id and p == page]
        others = [r for o, p, r in self.rows if o.state == order.state and o.id != order.id]
        return checks.verify(rate, mates, others, others)

    def answer(self, question: str | Ask, today: dt.date) -> Answer:
        q = question if isinstance(question, Ask) else understand(question, today)
        base = dict(ask={**asdict(q), "on": str(q.on or today)})
        on = q.on or today
        if q.nrega:
            return Answer("not_found", "मनरेगा की मज़दूरी अलग है। उसे केंद्र सरकार हर राज्य के लिए अलग से तय करती है, और वह दिहाड़ी के पास नहीं है।",
                          "MGNREGA work has a wage of its own, which the central government sets for each state. Dihadi does not have it.", **base)
        if q.state and q.state != "Central" and q.maybe_central:
            return Answer("need", "क्या यह केंद्र सरकार का काम है? रेलवे, खदान और सेना जैसे काम की दर अलग होती है।",
                          "Is this work for the central government? Railways, mines and the army, for example, have their own rates.", need=["sphere"], options=[dict(state="Central"), dict(state=q.state)], **base)
        if q.state and q.state not in self.states:
            cov, cov_en = ", ".join(HI_STATE.get(s, s) for s in self.states), ", ".join(self.states)
            return Answer("not_found", f"{HI_STATE.get(q.state, q.state)} का आदेश अभी दिहाड़ी के पास नहीं है, इसलिए कोई दर नहीं बताई जा सकती। अभी ये राज्य हैं: {cov}।",
                          f"Dihadi has no order for {q.state} yet, so it will not give a rate. It covers: {cov_en}.", **base)
        out = PLACES["outside"].get(q.state, {})
        if q.trade in out:
            return Answer("not_found", f"“{q.trade_word}” के लिए {HI_STATE.get(q.state, q.state)} में दर नहीं मिली। आदेश में इस काम की दर अलग है, या इसका नाम नहीं है। पन्ना देखें।",
                          f"No rate was found for '{q.trade_word}' in {q.state}. The order gives this work a rate of its own, or does not name it. Look at data/orders/{out['order']}.pdf, page {out[q.trade]}.", **base)
        need = [k for k in ("state", "category") if getattr(q, k) is None] + ["pay"] * bool(q.unclear_pay or q.shared and q.paid)
        one_hi, one_en = "यह रकम कई लोगों की है। एक आदमी को कितना मिलता है?", "That amount is for more than one person. How much does one person get?"
        if need:
            hi = {"state": "आप किस राज्य में काम करते हैं?", "category": "काम कैसा है: अकुशल, अर्ध-कुशल या कुशल?", "pay": "एक दिन के कितने मिलते हैं, या एक महीने के?"}
            en = {"state": "Which state do you work in?", "category": "What kind of work is it: unskilled, semi-skilled or skilled?", "pay": "How much is that for one day, or for one month?"}
            if q.shared and q.paid:
                hi["pay"], en["pay"] = one_hi, one_en
            return Answer("need", " ".join(hi[k] for k in need), " ".join(en[k] for k in need), need=need, options=[dict(state=s) for s in q.among], **base)
        rows = self.find(q.state, q.category, on, q.scope == "agriculture")
        sh, ch = HI_STATE.get(q.state, q.state), HI_CLASS.get(q.category, q.category)
        others = [c for c in ("unskilled", "semi-skilled", "skilled", "highly skilled") if self.find(q.state, c, on)] if not rows else []
        if others:  # the order has rates, but none for this grade
            return Answer("need", f"{sh} के आदेश में {ch} काम की अलग दर नहीं है। आपका काम इनमें से कौन सा है: {', '.join(HI_CLASS[c] for c in others)}?",
                          f"The {q.state} order has no separate rate for {q.category} work. Which of these is yours: {', '.join(others)}?", need=["category"], options=[dict(category=c) for c in others], **base)
        if not rows:
            return Answer("not_found", f"{sh} में {_hi_date(str(on))} के लिए {ch} काम की दर दिहाड़ी के पढ़े हुए किसी आदेश में नहीं मिली।",
                          f"No order Dihadi has read gives a rate for {q.category} work in {q.state} on {_en_date(str(on))}.", **base)
        if q.scope == "agriculture" and rows[0][0].no_farm:
            return Answer("not_found", f"{sh} के जो आदेश दिहाड़ी ने पढ़े हैं, उनमें खेती के काम की दर नहीं है।", f"The orders Dihadi has read for {q.state} give no rate for farm work.", **base)
        notes = []
        pay = lambda r: r.month if q.period == "month" and r.month else r.day or (r.month or 0) / (r.days or 26)
        town = town_of(q.text, PLACES["towns"].get(q.state, {}))[0] if not q.zone else None
        for k in ("scope", "zone", "label"):
            want = getattr(q, k) or (town if k == "zone" else None)
            if want:
                rows = [x for x in rows if want.lower() in getattr(x[2], k).lower()] or rows
        same: dict[tuple, set] = {}
        for _, _, r in rows:
            same.setdefault((r.zone, r.scope, r.label), set()).add((r.month, r.day))
        if any(len(v) > 1 for v in same.values()):  # one description, two rates: at least one was misplaced
            return Answer("doubtful", "इस आदेश से एक ही काम की दो अलग दरें पढ़ी गईं, इसलिए दिहाड़ी यह दर पक्की नहीं बता सकती। पन्ना खुद देखें।",
                          "Two different rates were read for the same work on this order, so Dihadi will not vouch for either. Please look at the page yourself.",
                          order=rows[0][0].id, page=rows[0][1], notes=notes, **base)
        verdicts = {q.paid is None or q.paid >= pay(x[2]) for x in rows}
        if len({pay(x[2]) for x in rows}) > 1 and (q.paid is None or len(verdicts) > 1):
            # Some of these rates are above the pay and some are not. Which one applies is the worker's to say.
            group = lambda *ks: lambda r: tuple(getattr(r, k) for k in ks)  # name only what the rate depends on
            for by in (("zone",), ("scope",), ("label",), ("zone", "scope"), ("scope", "label"), ("zone", "scope", "label")):
                split = {}
                for _, _, r in rows:
                    split.setdefault(group(*by)(r), set()).add(pay(r))
                if all(len(v) == 1 for v in split.values()):
                    break
            opts = sorted((dict(zip(by, k), rate=min(v)) for k, v in split.items()), key=lambda o: -o["rate"])
            lo, hi = opts[-1]["rate"], opts[0]["rate"]
            return Answer("need", f"{sh} के आदेश में {ch} काम की एक से ज़्यादा दरें हैं, {rs(lo)} से {rs(hi)} तक। आपकी कौन सी है?",
                          f"The {q.state} order has more than one rate for {q.category} work, from {rs(lo)} to {rs(hi)}. Which is yours?", need=list(by), options=opts, order=rows[0][0].id, page=rows[0][1], **base)
        order, page, rate = min(rows, key=lambda x: pay(x[2]))
        if len({pay(x[2]) for x in rows}) > 1:
            notes.append(f"The order prints {len({pay(x[2]) for x in rows})} different rates for {q.category} work. This is the lowest, for {', '.join(x for x in (rate.scope, rate.zone) if x) or rate.label}.")
        if q.job:
            notes.append(f"'{q.job}' was taken as {q.category} work. If your work is graded differently, choose the grade.")
        ended = PLACES["ended"].get(order.id)
        ended = ended if ended and str(on) > ended["until"] else None
        if ended:
            notes.append(f"This order ended on {_en_date(ended['until'])}. " + ("Dihadi does not have the one after it." if "next" not in ended else f"A newer one, from {_en_date(ended['from'])}, is in data/orders/{ended['next']}.pdf, page {ended['page']}. Dihadi has not read it yet."))
        elif (on - dt.date.fromisoformat(rate.effective)).days > 200:
            notes.append(f"This is the newest order Dihadi has for {q.state} on that day. A newer one may exist.")
        if q.hours:
            notes.append(f"The rate is for a normal day's work, usually 8 hours. For {q.hours} hours more may be due.")
        kind = q.period if getattr(rate, q.period) is not None else ("month" if rate.month is not None else "day")
        due = getattr(rate, kind)
        found = self.verify(order, page, rate)
        paid, short = q.paid, None
        if paid is not None and kind != q.period:
            if rate.days:  # only with a divisor that this order itself shows
                due_cmp = due / rate.days if q.period == "day" else due * rate.days
                notes.append(f"The order prints only {rs(due)} a {kind}. It counts {rate.days} days in a month, which makes {rs(round(due_cmp, 2))} a {q.period}.")
                short = round(due_cmp - paid, 2)
            else:
                notes.append(f"The order prints only a {'monthly' if kind == 'month' else 'daily'} rate, and not how many days it covers, so the two cannot be compared.")
        elif paid is not None:
            short = round(due - paid, 2)
        common = dict(order=order.id, page=page, kind=kind, rate=rate.json(), checks=[asdict(c) for c in found], notes=notes, **base)
        per_hi, per_en = ("रोज़", "a day") if kind == "day" else ("महीना", "a month")
        when_hi, when_en = _hi_date(rate.effective), _en_date(rate.effective)
        head_hi = f"{sh} के आदेश में {ch} काम की दर {rs(due)} {per_hi} है, {when_hi} से लागू।"
        head_en = f"The {q.state} order sets {rs(due)} {per_en} for {q.category} work, from {when_en}."
        right = checks.settles(rate, found, [r for o, p, r in self.rows if o.state == order.state and o.id != order.id])
        if right is not None:
            notes.append(f"The page prints {rs(rate.month if rate.base_period == 'month' else rate.day)}. Its own sum and the next order both say {rs(right)}.")
        if any(not c.ok for c in found):
            return Answer("doubtful", f"इस पन्ने का एक अंक बाकी हिसाब से मेल नहीं खाता, इसलिए दिहाड़ी यह दर पक्की नहीं बता सकती। पन्ना खुद देखें।",
                          "One figure on this page does not agree with the rest, so Dihadi will not vouch for the rate. Please look at the page yourself.", **common)
        if short is not None and short <= 0 and q.less == "back":  # what is left may be below the rate
            return Answer("need", "कुछ पैसा वापस देना पड़ता है। वापस देने के बाद आपके पास कितना बचता है, एक दिन का या एक महीने का? " + head_hi,
                          "Part of this pay is given back. How much do you keep after that, for one day or for one month? " + head_en, need=["pay"], **common)
        if short is not None and short <= 0 and q.less == "cut":
            notes.append(f"Money is cut from the {rs(paid)}, so Dihadi does not say whether the pay is enough. It cannot tell whether the cut is allowed.")
            short = None
        if q.owed and paid is not None:
            notes.append("You say wages are owed. Dihadi compares only the rate, so it does not say that all is well. The labour office can be asked about unpaid wages.")
            short = short if short and short > 0 else None
        if short is None:
            return Answer("rate", head_hi, head_en, **common)
        unit_hi, unit_en = ("रोज़", "a day") if q.period == "day" else ("महीना", "a month")
        if short > 0:
            return Answer("below", f"आपको {rs(short)} {unit_hi} कम मिल रहे हैं। " + head_hi, f"You are being paid {rs(short)} {unit_en} less than this order's rate. " + head_en, short_by=short, **common)
        if_hi = f" यह तभी सही है जब पूरे {rs(paid)} आपको समय पर मिलते हों, आम दिन के काम के, और कुछ लौटाना न पड़ता हो।"
        if_en = f" This holds only if you really get the whole {rs(paid)} on time, for a normal day's work, and give none of it back."
        if ended:  # enough for an order that has ended says nothing about today
            return Answer("ended", f"यह आदेश {_hi_date(ended['until'])} को ख़त्म हो गया। उसके बाद का आदेश दिहाड़ी ने अभी पढ़ा नहीं। " + head_hi + if_hi,
                          f"This order ended on {_en_date(ended['until'])}. Dihadi has not read the one after it yet. " + head_en + if_en, short_by=short, **common)
        if (on - dt.date.fromisoformat(rate.effective)).days > 200:
            return Answer("meets", "आपकी मज़दूरी इस पुराने आदेश की दर से कम नहीं है। नया आदेश आ चुका हो सकता है। " + head_hi + if_hi, "Your pay is not below the old order's rate. A newer order may exist. " + head_en + if_en, short_by=short, **common)
        return Answer("meets", "आपकी मज़दूरी इस आदेश की दर से कम नहीं है। " + head_hi + if_hi, "Your pay is not below this order's rate. " + head_en + if_en, short_by=short, **common)
