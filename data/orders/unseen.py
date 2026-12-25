"""Lists the orders kept out of the table work. set: how each was used. also: pages that carry the date or the scope."""
import hashlib
import json
import pathlib

H = pathlib.Path(__file__).parent
W = "https://github.com/peopleandlaws/minimum-wages-india"
D = "https://labour.delhi.gov.in/sites/default/files/Labour/generic_multiple_files/"
A = "https://labourcommissioner.assam.gov.in/sites/default/files/public_utility/"
O = [  # id, state, set, signed, rate pages, other pages, source
    ("assam_2024-12", "Assam", "english", "2025-06-14", [2], [1], "https://labour.assam.gov.in/"),
    ("assam-contract_2025-01", "Assam", "english", "2025-03-25", [1], [], A + "document%20%2843%29%20%281%29.pdf"),
    ("assam-contract_2025-07", "Assam", "english", None, [1], [], A + "VDA%20W.E.F%2001.07.2025%20TO%2031.12.2025.pdf"),
    ("delhi_2019-10", "Delhi", "english", "2019-10-23", [2], [1], D + "5da.pdf"),
    ("delhi_2018-10", "Delhi", "english", "2018-10-26", [1], [2], D + "mwcabinet.pdf"),
    ("arunachal_2016-04", "Arunachal Pradesh", "english", None, [2], [1, 3], W),
    ("meghalaya_2025-04", "Meghalaya", "english", "2025-07-21", [3], [], "https://megpns.gov.in/gazette/2025/08/04-08-25-X.pdf"),
    ("manipur_2025-02", "Manipur", "english", "2025-02-27", [4, 5, 6], [2, 3], W),
    ("tripura_2025-10", "Tripura", "english", "2025-10-28", [1, 7], [], W),
    ("himachal_2025-04", "Himachal Pradesh", "english", "2025-06-24", [3, 4], [], W),
    ("mizoram_1999-11", "Mizoram", "english", "1999-11-23", [1, 2], [], "https://mizoramassembly.in/storage/Assembly/Gazette/EO/GZEO28ISS_351.pdf"),
    ("jharkhand_2025-10", "Jharkhand", "english", "2025-11-03", [14, 15, 16], [4], W),
    ("jharkhand_2025-10", "Jharkhand", "hindi work", "2025-11-03", [7, 8, 9], [2], W),
    ("haryana_2025-07", "Haryana", "hindi work", "2025-10-30", [2], [1], W),
    ("uttar-pradesh_2025-10", "Uttar Pradesh", "hindi work", "2025-09-26", [1], [], W),
    ("uttarakhand_2024-04", "Uttarakhand", "hindi", "2024-03-15", [1], [], W),
    ("bihar_2025-10", "Bihar", "hindi", "2025-09-23", [4], [1], W),
    ("madhya-pradesh_2025-10", "Madhya Pradesh", "hindi", "2025-10-01", [7, 11], [3], W),
    ("chhattisgarh_2025-10", "Chhattisgarh", "hindi", "2025-09-29", [4, 13], [3], W),
    ("rajasthan_2023-01", "Rajasthan", "hindi", "2024-12-13", [3, 4, 5], [1, 6], W),
    # Added after the rules had been corrected on everything above, for a second blind test.
    ("andhra-pradesh_2025-04", "Andhra Pradesh", "new layout", "2025-04-07", [18, 20, 22, 23], [1], W),
    ("telangana_2026-06", "Telangana", "new layout", "2026-05-30", [2], [1], "https://simpliance.in/download/file/dXBsb2Fkcy9nb3Z0bm90aWZpY2F0aW9uL1RoZSBUZWxhbmdhbmEgTWluaW11bSBXYWdlcyAgTm90aWZpY2F0aW9uIChKdW5lMjAyNikucGRm"),
    ("tripura_2026-10", "Tripura", "next issue", "2026-12-08", [1, 8, 15, 17, 33], [], "https://ascent-hr.com/wp-content/uploads/2026/12/Tripura_revision-of-minimum-wages-and-VDA-for-various-employments.pdf"),
    # Third blind test, added when Patram's own list had become the answer for pages the rules cannot place.
    # Neither is the order itself: one is a printed handbook, the other an employer's summary of the orders.
    ("karnataka_2025-04", "Karnataka", "third", None, [1, 2, 3], [], W),
    ("maharashtra_2025-01", "Maharashtra", "third", None, [1, 2, 3], [], W),
]
old = json.loads((H / "unseen.json").read_text())  # the fourth and fifth tests are listed in the file itself
out = [dict(id=i, state=s, set=t, signed=g, pages=p, also=x, source=u, sha256=hashlib.sha256((H / f"{i}.pdf").read_bytes()).hexdigest()) for i, s, t, g, p, x, u in O]
out += [o for o in old if (o["id"], o["set"]) not in {(i, t) for i, _, t, *_ in O}]
(H / "unseen.json").write_text(json.dumps(out, indent=1) + "\n")
print(len(out), "entries,", sum(len(o["pages"]) for o in out), "rate pages,", sum(len(o["also"]) for o in out), "others")
