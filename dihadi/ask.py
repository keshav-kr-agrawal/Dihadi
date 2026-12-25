"""Understand a worker's question, in Hindi, Hinglish, English, Bengali, Punjabi, Odia or Assamese, without guessing.

Anything not said stays None, and the app asks for it. Job words are matched to a skill class
from the job lists that orders themselves print (Chandigarh, Sikkim), and the answer says so.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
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

# People name their city more often than their state.
CITIES = {
    "Delhi": "narela|bawana|okhla|नरेला|बवाना|ओखला",
    "Odisha": "rourkela|sambalpur|berhampur|राउरकेला|संबलपुर|कटक", "Assam": "dibrugarh|silchar|jorhat|डिब्रूगढ़|सिलचर",
    "Punjab": "patiala|bathinda", "Haryana": "sonipat|manesar|rohtak|hisar|karnal|ambala|bahadurgarh|rewari|रोहतक|हिसार|करनाल|अंबाला|बहादुरगढ़|रेवाड़ी|गुडगांव|फ़रीदाबाद",
    "Uttar Pradesh": "greater noida|meerut|allahabad|prayagraj|gorakhpur|bareilly|aligarh|moradabad|jhansi|mathura|ayodhya|banaras|saharanpur|firozabad|मेरठ|इलाहाबाद|प्रयागराज|गोरखपुर|बरेली|अलीगढ़|मुरादाबाद|झांसी|मथुरा|आगरा|वाराणसी|बनारस|अयोध्या|ग़ाज़ियाबाद|गाज़ियाबाद|सहारनपुर|फिरोजाबाद|फ़िरोज़ाबाद",
    "Bihar": "gaya|muzaffarpur|bhagalpur|darbhanga|purnia|begusarai|chhapra|siwan|गया जिला|मुजफ्फरपुर|मुज़फ़्फ़रपुर|भागलपुर|दरभंगा|पूर्णिया|बेगूसराय|छपरा|सीवान",
    "Rajasthan": "udaipur|ajmer|bikaner|bhilwara|alwar|bhiwadi|jaisalmer|उदयपुर|अजमेर|बीकानेर|भीलवाड़ा|अलवर|भिवाड़ी|जोधपुर|जैसलमेर",
    "Madhya Pradesh": "gwalior|jabalpur|ujjain|pithampur|rewa|satna|ग्वालियर|जबलपुर|उज्जैन|पीथमपुर|रीवा|सतना|एमपी|इन्दौर",
    "Maharashtra": "thane|nashik|navi mumbai|aurangabad|kolhapur|solapur|bhiwandi|pimpri|ठाणे|नासिक|नाशिक|नागपुर|भिवंडी|कोल्हापुर", "Gujarat": "bhavnagar|jamnagar|vapi|morbi|gandhinagar|ankleshwar|राजकोट|वडोदरा|वापी|मोरबी|भावनगर|जामनगर",
    "Karnataka": "mysore|hubli|mangalore|mangaluru|belgaum|मैसूर|हुबली|मंगलौर|बंगलौर|बेंगलूरु", "Tamil Nadu": "madurai|trichy|salem|hosur|tirupur|मदुरै|कोयंबटूर|तिरुपुर|तिरुप्पुर", "Kerala": "cochin|kozhikode|thrissur|trivandrum|ernakulam|perumbavoor|तिरुवनंतपुरम|कोझिकोड",
    "Telangana": "secunderabad|warangal|karimnagar|nizamabad|सिकंदराबाद|वारंगल|करीमनगर|निजामाबाद", "Andhra Pradesh": "guntur|tirupati|nellore|kurnool|विशाखापत्तनम|विशाखापट्टनम|विशाखापटनम|वाइज़ैग|विज़ाग|गुंटूर|तिरुपति",
    "West Bengal": "siliguri|asansol|durgapur|haldia|सिलीगुड़ी|आसनसोल|दुर्गापुर|हावड़ा", "Jharkhand": "bokaro|hazaribagh|deoghar|giridih|बोकारो|हज़ारीबाग|हजारीबाग|देवघर|गिरिडीह|जमशेदपुर|धनबाद|टाटानगर",
    "Chhattisgarh": "bhilai|bilaspur|korba|raigarh|durg|भिलाई|बिलासपुर|कोरबा|रायगढ़|दुर्ग", "Uttarakhand": "rishikesh|rudrapur|haldwani|roorkee|हरिद्वार|ऋषिकेश|रुद्रपुर|हल्द्वानी|रुड़की",
    "Himachal Pradesh": "baddi|solan|manali|बद्दी|सोलन|मनाली", "Goa": "margao|vasco|मडगांव",
}
STATES = {s: "|".join(x for x in (w, CITIES.get(s)) if x) for s, w in STATES.items()}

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
    ("unskilled", r"mazdoor|majdoor|mazdur|majdur|labour|labourer|laborer|beldar|coolie|khalasi|sweeper|safai|cleaner|chowkidar|watchman|peon|mali|gardener|loader|packer|"
                  r"guard|security guard|securityguard|office boy|house ?keeping|loading|unloading|packing|palledar\w*|beldari|majduri|majdoori|mazduri|mazdoori|"
                  r"गार्ड|सिक्योरिटी|सिक्यूरिटी|ऑफिस बॉय|हाउसकीपिंग|लोडिंग|लोडर|पैकिंग|पल्लेदारी|बेलदारी|मज़दूर|मजदूर|मज़दूरी|मजदूरी|लेबर|बेलदार|कुली|खलासी|सफाई|सफ़ाई|झाड़ू|चौकीदार|चपरासी|माली|दिहाड़ीदार|पल्लेदार|हम्माल|ईंट ढो"),
    ("skilled", r"mason|raj ?mistri|rajmistri|electrician|carpenter|welder|painter|plumber|driver|turner|fitter|mechanic|bar ?bender|(?:raj|bijli|tile|plumber)? ?mist[er]*[iy]|राजमिस्त्री|राज मिस्त्री|मिस्त्री|बिजली मिस्त्री|इलेक्ट्रीशियन|बढ़ई|वेल्डर|पेंटर|प्लंबर|प्लम्बर|ड्राइवर|ड्राईवर|कारपेंटर|कारपेन्टर|फिटर|फ़िटर|मैकेनिक|मिस्तरी|बार बेंडर|सरिया बाँध\w*"),
    ("semi-skilled", "assistant electrician|assistant fitter|assistant welder|gate ?keeper|sales ?man|store ?keeper|सेल्समैन|सहायक मिस्त्री"),
    ("unskilled", "helper|हेल्पर"),  # a mason's helper is a helper
]

MONTHS = {
    1: "jan|january|जनवरी", 2: "feb|february|फरवरी|फ़रवरी", 3: "mar|march|मार्च", 4: "apr|april|अप्रैल", 5: "may|मई", 6: "june?|जून",
    7: "july?|जुलाई", 8: "aug|august|अगस्त", 9: "sept?|september|सितंबर|सितम्बर", 10: "oct|october|अक्टूबर|अक्तूबर", 11: "nov|november|नवंबर|नवम्बर", 12: "dec|december|दिसंबर|दिसम्बर",
}
_MONTHLY = r"month|monthly|सैलरी|pagar|tankh|महीन|माह|मासिक|mahin|mahina|salary|तनख्वाह|तनख़्वाह|वेतन|पगार|per month|p\.?m\b"
_DAILY = r"day|daily|roj|दिन|रोज|रोज़|दिहाड़ी|दिहाडी|दैनिक|\bdin\b|\broz|dihadi"
_MONEY = r"rs\b|rupa?y?e+s?|रु|रुप"
# Pay counted in any other way cannot be set beside an order, which prints a day or a month. So it is asked about, never converted.
OTHER = (r"(?:per|an|each|every|/) ?(?:hours?|hrs?)\b|\bhourly|\bghant[aeo]\w*|घंट|घण्ट|ঘণ্ট|ঘন্ট|ਘੰਟ|ଘଣ୍ଟା|\bweek(?:s|ly)?\b|\bhaft\w*|हफ्त|हफ़्त|सप्ताह|সপ্তাহ|হপ্তা|ਹਫ਼ਤ|ਹਫਤ|ସପ୍ତାହ|"
         r"\bfortnight\w*|पखवाड़|(?:per|a|each|every) (?:year|annum|shift|night|trip|piece|bag|brick|thousand)\b|\byearly|\bannual\w*|\blpa\b|सालाना|(?:प्रति|हर|एक) (?:साल|शिफ्ट|फेरा|नग|पीस|बोरी|ईंट|हज़ार|हजार)|\bpiece ?rate|\btheke\b|ठेके (?:पर|का|के|में)|फुट के|per sq\w*|(?:हज़ार|हजार|सौ|ha[zj]a+r|sau|thousand|hundred|\d+) ?(?:ईंट|ईट|पीस|नग|बोरी|(?:eent|bricks?|pieces?|bags?)\b)")
_WEAK = r"salary|pagar|tankh|सैलरी|तनख|वेतन|पगार|বেতন|মাইনে|মাহিনা|ਤਨਖ|ଦରମା|ବେତନ|দৰমহা|दिहाड़ी|दिहाडी|dihadi|ਦਿਹਾੜੀ|হাজিরা|হাজিৰা"  # just "wages", when the sentence also says how they are counted
_N_DAYS = r"(?<![\d.,])(\d{1,2})[ -]*(?:days?|din|dino|दिनों|दिन|দিন|ਦਿਨਾਂ|ਦਿਨ|ଦିନ)"
_N_HOURS = r"(?<![\d.,])(\d{1,2})[ -]*(?:hours?|hrs?|ghant\w*|घंट\w*|घण्ट\w*|ঘণ্টা|ঘন্টা|ਘੰਟੇ?|ଘଣ୍ଟା)"

# Amounts said in words. Speech gives figures, but people type "छह सौ", "15k" and "साढ़े पाँच सौ".
_UNITS = "एक ek one|दो do two|तीन teen three|चार char chaar four|पाँच|पांच paanch panch five|छह छः छे chhe che chah six|सात saat sat seven|आठ aath eight|नौ nau nine"
_TO_99 = """दस das ten,ग्यारह gyarah eleven,बारह barah twelve,तेरह terah thirteen,चौदह chaudah fourteen,पंद्रह पन्द्रह pandrah fifteen,सोलह solah sixteen,सत्रह satrah seventeen,अठारह atharah eighteen,उन्नीस unnis nineteen,
बीस bees twenty,इक्कीस,बाईस,तेईस,चौबीस,पच्चीस pachis pachchis,छब्बीस,सत्ताईस,अट्ठाईस,उनतीस,तीस tees thirty,इकतीस,बत्तीस,तैंतीस,चौंतीस,पैंतीस paintis,छत्तीस,सैंतीस,अड़तीस,उनतालीस,चालीस chalis forty,इकतालीस,बयालीस,तैंतालीस,चवालीस,पैंतालीस paintalis,छियालीस,सैंतालीस,अड़तालीस,उनचास,
पचास pachas pachaas fifty,इक्यावन,बावन,तिरपन,चौवन,पचपन pachpan,छप्पन,सत्तावन,अट्ठावन,उनसठ,साठ saath sixty,इकसठ,बासठ,तिरसठ,चौंसठ,पैंसठ painsath,छियासठ,सड़सठ,अड़सठ,उनहत्तर,सत्तर sattar seventy,इकहत्तर,बहत्तर,तिहत्तर,चौहत्तर,पचहत्तर pachhattar pachattar,छिहत्तर,सतहत्तर,अठहत्तर,उनासी,
अस्सी assi eighty,इक्यासी,बयासी,तिरासी,चौरासी,पचासी pachasi,छियासी,सत्तासी,अट्ठासी,नवासी,नब्बे nabbe ninety,इक्यानवे,बानवे,तिरानवे,चौरानवे,पंचानवे pachanve,छियानवे,सत्तानवे,अट्ठानवे,निन्यानवे"""
NUMBERS = {w: n for n, ws in enumerate([u.replace("|", " ") for u in re.sub(r"(पाँच)\|", r"\1 ", _UNITS).split("|")] + _TO_99.replace("\n", "").split(","), 1) for w in normalize("NFC", ws).split()}
_HUNDRED = "सौ|sau|soo|hundred|শো|শত|শ|ਸੌ|ଶହ"
_THOUSAND = "हज़ार|हजार|hazaar|hazar|hajar|hajaar|thousand|k|হাজার|হাজাৰ|ਹਜ਼ਾਰ|ਹਜਾਰ|ହଜାର"
_HALF = {"सवा": .25, "sava": .25, "sawa": .25, "पौने": -.25, "paune": -.25, "साढ़े": .5, "साढे": .5, "sadhe": .5, "saadhe": .5, "sadhey": .5}
_WHOLE = {"सवा": 1.25, "sava": 1.25, "sawa": 1.25, "डेढ़": 1.5, "डेढ": 1.5, "dedh": 1.5, "ढाई": 2.5, "dhai": 2.5}
_AFTER = r"\s*(?:$|[,.;:?!।/₹)\-]|(?:rs|rupa?y?e\w*|रु|टका|টাকা|টকা|ਰੁ|ଟଙ୍କା|per|a|an|every|each|for|in|only|day|daily|month|salary|pagar|tankh|wage|ro[zj]|din|dihadi|mahin|haft|ghant|ka|ke|ki|hi|he|hai|mil|det|de|pa|tak|me|mein|प्रति|हर|रोज|दिन|दिहाड़ी|दिहाडी|सैलरी|तनख|पगार|वेतन|मही|माह|हफ|हफ़|सप्ता|घंट|का|के|की|ही|है|हैं|मिल|दे|पा|तक|में|मे|एक|[\u0980-\u0B7F]))"  # what may follow an amount that is complete

# The same lists, with the other languages' words. Letters are put in one form, since a phone may send either.
_nfc = lambda s: normalize("NFC", s)
_more = lambda known, kind: _nfc("|".join(x for x in (known, words(kind)) if x))
STATES = {s: _more(w, s) for s, w in STATES.items()}
CLASSES = [(c, _more(w, c)) for c, w in CLASSES]
JOBS = [(c, _more(w, "helper" if w.startswith("helper") else f"job {c}")) for c, w in JOBS]
_skilled = dict(JOBS)["skilled"]  # the assistant of any skilled worker is semi-skilled
JOBS = [(c, w + _nfc(f"|(?:assistant|असिस्टेंट|असिस्टेन्ट|सहायक|সহকারী|সহকাৰী|ਸਹਾਇਕ|ਅਸਿਸਟੈਂਟ|ସହକାରୀ)[ -](?:{_skilled})") if c == "semi-skilled" else w) for c, w in JOBS]
MONTHS = {n: _more(w, f"month {n}") for n, w in MONTHS.items()}
CENTRAL, MAYBE_CENTRAL, AREA_A = _more(CENTRAL, "central"), _more(MAYBE_CENTRAL, "maybe"), _more(AREA_A, "area a")
WORK = [(k, _more(w, k)) for k, w in WORK]
_MONTHLY, _DAILY, _MONEY = _more(_MONTHLY, "monthly"), _more(_DAILY, "daily"), _more(_MONEY, "money")

OTHER, _WEAK, _N_DAYS, _N_HOURS, _HUNDRED, _THOUSAND, _AFTER = map(_nfc, (OTHER, _WEAK, _N_DAYS, _N_HOURS, _HUNDRED, _THOUSAND, _AFTER))
_HALF, _WHOLE = ({_nfc(k): v for k, v in d.items()} for d in (_HALF, _WHOLE))
_IN_MONTH = f"(?:{'|'.join(MONTHS.values())})(?:\\s+20\\d\\d)?\\s*(?:{_MONTHLY})"  # "in the month of March" says when, not how the pay is counted
_DIGITS = str.maketrans("०१२३४५६७८९০১২৩৪৫৬৭৮৯੦੧੨੩੪੫੬੭੮੯୦୧୨୩୪୫୬୭୮୯", "0123456789" * 4, "\u200c\u200d")
_IN = r"\w\u0900-\u0963\u0966-\u0B7F"  # letters and signs of these scripts, but not the full stop between them
_B, _E = f"(?<![{_IN}])", f"(?![{_IN}])"
_E_ = _E

_N = r"\d+(?:\.\d+)?|" + "|".join(sorted(NUMBERS, key=len, reverse=True))
_NOW = r"\b(?:ab|abhi|now)\b|अब|अभी"  # "earlier 400, now 450"
_WORDS = _B + f"(?:(?:({'|'.join(_HALF)})\\s+)?({_N})|({'|'.join(_WHOLE)}))\\s*({_THOUSAND}|{_HUNDRED}){_E}(?:\\s*({_N})(?:\\s*({_HUNDRED}){_E}(?:\\s*({_N}){_E})?|{_E}))?"

# Where someone comes from is not where they work. What stands beside a place's name tells the two apart.
HOME_AFTER = _nfc(r"\s*(?:(?:ka|ke|ki|se|का|के|की|से)\s+(?:hu|hun|hoon|hoo|hai|hain|aaya|aya|aaye|aye|rehne|rahne|हूँ|हूं|हु|हैं|है|आया|आये|आए|आई|रहने|रहनेवाला|निवासी)" + _E_ + r"|(?:me|mein|main|में|मे)\s+(?:mera |मेरा )?(?:ghar|gaon|घर|गाँव|गांव)" + _E_ + r"|\s*(?:ਤੋਂ|ਦਾ ਰਹਿਣ|থেকে|ৰ পৰা|র বাসিন্দা|ରୁ ଆସି))")
HOME_BEFORE = r"(?:\bfrom|native of|belong to|home is|born in|village in|ghar|gaon|घर|गाँव|गांव)\s+$"
WORK_AFTER = _nfc(r"\s*(?:(?:me|mein|mei|main|mai|में|मे|ਵਿੱਚ|ਵਿਚ)" + _E_ + r"|(?<=তে)|(?<=ত)|(?<=ରେ))")
WORK_BEFORE = r"\b(?:in|at)\s+$"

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
    among: list[str] = field(default_factory=list)  # places named, when it is not clear which one the work is in
    unclear_pay: bool = False  # pay was given, but not for a day or a month


WAGES = _nfc("मज़दूरी|मजदूरी|ma[jz]d(?:u|oo)ri")


def _find(words: str, t: str):
    return re.search(_B + "(?:" + words + ")" + _E, t, re.I)


def understand(text: str, today: dt.date | None = None) -> Ask:
    t = _nfc(text).translate(_DIGITS)
    a = Ask(text, on=today)
    a.lang = next((k for k, r in SCRIPTS if re.search(r, t)), None) or ("hi" if _find("kya|mein|hai|milta|milte|roz|rupaye|dihadi|mujhe|kitn[aie]", t) else "en")
    a.state, a.among = _place(t)
    if _find(CENTRAL, t):
        a.state, a.among = "Central", []
        a.zone = "Area A" if _find(AREA_A, t) else None
    elif m := _find(MAYBE_CENTRAL, t):
        a.maybe_central = m[0]
    a.scope = next((s for s, w in WORK if _find(w, t)), None)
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
            if m and (not re.fullmatch(WAGES, m[0], re.I) or re.search(re.escape(m[0]) + r" (?:का काम|कर|kar|ka kaam)", t, re.I)):
                a.category, a.job = cls, m[0]
                break
    a.on = _when(t, today)
    a.paid, a.period, a.unclear_pay = _pay(t)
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


def _place(t: str) -> tuple[str | None, list[str]]:
    """The state someone works in, and the ones to choose from when several are named and nothing says which."""
    def meant(m):
        return m and not (m[0].lower() == "up" and "UP" not in t)
    for part in reversed(re.split(r"\s*[,।]\s*", t)):  # a place on its own between commas is a choice, and the last one stands
        alone = [s for s, w in STATES.items() if re.fullmatch("(?:" + w + ")", part.strip(), re.I)]
        if alone and part.strip() != "up":
            return alone[0], []
    hits = sorted((m.start(), -len(m[0]), s, m) for s, w in STATES.items() if meant(m := _find(w, t)))
    hits = [h for i, h in enumerate(hits) if not any(g[0] <= h[0] < g[3].end() for g in hits[:i])]  # "west bengal" is one place
    home = [h for h in hits if re.match(HOME_AFTER, t[h[3].end():], re.I) or re.search(HOME_BEFORE, t[:h[0]], re.I)]
    left = [h for h in hits if h not in home]
    if len(left) > 1:
        left = [h for h in left if re.compile(WORK_AFTER, re.I).match(t, h[3].end()) or re.search(WORK_BEFORE, t[:h[0]], re.I)] or left
    if len(left) == 1:
        return left[0][2], []
    return None, [h[2] for h in left if len(left) > 1]


def _value(m) -> float:
    n = lambda w: 0 if not w else float(w) if w[0].isdigit() else NUMBERS[w.lower()]  # noqa: E731
    half, first, whole, big, second, hundred, last = m.groups()
    size = 100 if re.fullmatch(_HUNDRED, big, re.I) else 1000
    v = (_WHOLE[whole.lower()] if whole else n(first) + _HALF.get((half or "").lower(), 0)) * size
    return v + n(second) * (100 if hundred else 1) + n(last)


def _pay(t: str) -> tuple[float | None, str, bool]:
    """What was paid, whether for a day or a month, and whether the amount was given in a way that must be asked about."""
    s = re.sub(_IN_MONTH, " ", re.sub(r"\b\d{1,2}[./-]\d{1,2}[./-]20\d\d\b", " ", t), flags=re.I)
    s = re.sub(f"{_B}({'|'.join(sorted(NUMBERS, key=len, reverse=True))})(?=[ -]*(?:days?|din|दिन))", lambda m: str(NUMBERS[m[1].lower()]), s, flags=re.I)
    part = False

    def figure(m):
        nonlocal part
        part |= not re.match(_AFTER, m.string[m.end():], re.I)
        return f"{_value(m):.10g}"
    s = re.sub(_WORDS, figure, s, flags=re.I)
    s = re.sub(_N_HOURS, lambda m: " " * len(m[0]) if int(m[1]) >= 6 else m[0], s, flags=re.I)  # the length of a day's work
    seen = lambda w: [m for m in re.finditer(w, s, re.I) if not (m[0][0].isascii() and m[0][0].isalpha() and s[:m.start()][-1:].isascii() and s[:m.start()][-1:].isalpha())]  # noqa: E731
    counted = [(m.start(), m.end(), "day" if int(m[1]) == 1 else "month" if 24 <= int(m[1]) <= 31 else "other") for m in re.finditer(_N_DAYS, s, re.I)]
    units = [*counted, *((m.start(), m.end(), "other") for m in seen(OTHER))]
    units += [(m.start(), m.end(), k) for w, k in ((_DAILY, "day"), (_MONTHLY, "month")) for m in seen(w) if not any(x <= m.start() < y for x, y, _ in counted)]
    weak = [u for u in units if re.match(_WEAK, s[u[0]:], re.I)]
    units = [u for u in units if u not in weak]
    kinds, weaker = {u[2] for u in units}, {u[2] for u in weak}
    usual = "month" if "month" in kinds | weaker and "day" not in kinds | weaker else "day"
    nums = [(m.start(), m.end(), float(m[0].replace(",", ""))) for m in re.finditer(r"(?<!\d)(?<!\d\.)\d[\d,]*(?:\.\d+)?", s) if not any(x <= m.start() < y for x, y, _ in counted)]
    money = [n for n in nums if re.search(r"(₹|rs\.?|रु\.?|रुपए?|inr|ਰੁ\.?|ਰੁਪਏ|টাকা|টকা|ଟଙ୍କା)\s*$", s[max(0, n[0] - 8):n[0]], re.I) or re.match(r"[\d,.]*\s*(/-|₹|" + _MONEY + ")", s[n[0]:], re.I)]
    pick = money or [n for n in nums if 80 <= n[2] <= 60000 and not 2010 <= n[2] <= 2035]
    if not pick:  # an amount in words that were not understood is asked for again
        return None, usual, bool(re.search(f"{_B}(?:{_HUNDRED}|{_THOUSAND}|lakh|लाख){_E}", s, re.I)) or bool(nums) and "other" in kinds
    now = re.search(_NOW, s, re.I) if len(pick) > 1 else None
    p, q, v = next((n for n in pick if now and n[0] > now.start()), pick[0])
    away = lambda u: u[0] - q if u[0] >= q else p - u[1]  # noqa: E731
    near = min(units, key=away, default=None)
    if part or near and near[2] == "other":
        return None, usual, True
    kind = near[2] if near else usual if weak else "month" if v >= 4000 else "day"
    if kind == "day" and v >= 4000:  # no order prints this for a day
        if near and away(near) <= 12 and "month" not in kinds | weaker:
            return None, usual, True
        kind = "month"
    if kind == "month" and v < 1500:
        return None, "month", True
    return v, kind, False
