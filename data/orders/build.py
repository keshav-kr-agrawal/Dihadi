"""Lists every order in the collection: where it came from, its hash, and which pages carry rates."""
import hashlib, json, pathlib
H = pathlib.Path(__file__).parent
D = "https://labour.delhi.gov.in/sites/default/files/Labour/generic_multiple_files/"
W = "https://github.com/peopleandlaws/minimum-wages-india"
O = [  # id, state, what it is, signed, rate pages, source
    ("delhi_2025-04", "Delhi", "F.No.(142)/02/MW/VII/Part file/211-241", "2025-04-15", [1], D + "da15april2025.pdf"),
    ("delhi_2024-10", "Delhi", "F.No.(142)/02/MW/VII/Part file/3478-3495", "2024-09-26", [1, 2], D + "da_oct_2024.pdf"),
    ("delhi_2024-04", "Delhi", "F.No.(142)/02/MW/VII/Part file/3502-3519", "2024-09-26", [1], D + "da_april_24.pdf"),
    ("delhi_2023-10", "Delhi", "F.No.(142)/02/MW/VII/Part file/5206-5224", "2023-10-23", [1], D + "minimum_wages.pdf"),
    ("delhi_2023-04", "Delhi", "F.No.(142)/02/MW/VIII/Part file/429-443", "2023-04-20", [1], D + "minimum_wages_current.pdf"),
    ("delhi_2022-04", "Delhi", "F.No.12(142)/02/MW/VII/Partfile/2618-2641", "2022-05-23", [1], D + "1da.pdf"),
    ("delhi_2021-10", "Delhi", "F.No.12(142)/02/MW/VIII/Part file/4456", "2021-11-11", [1, 2], D + "2damworder.pdf"),
    ("delhi_2021-04", "Delhi", "F.No.12(142)/02/MW/VII/Partfile/2044-2055", "2021-06-18", [1, 2], D + "3da.pdf"),
    ("delhi_2020-10", "Delhi", "F.No.12(142)/02/MW/VII/Partfile/3786-3809", "2020-12-07", [1], D + "4da.pdf"),
    ("andaman_2025-07", "Andaman and Nicobar Islands", "Order No. 357", "2025-07-08", [1], W),
    ("odisha_2025-04", "Odisha", "No. 2602/LC", "2025-04-30", [1], W),
    ("mizoram_2023-04", "Mizoram", "No.B.14015/4/2010-LESDE/417", "2023-06-16", [1], W),
    ("nagaland_2019-06", "Nagaland", "NO. LAB-1/6/2004 (Pt-II)", "2019-06-14", [1, 2], W),
    ("assam_2024-06", "Assam", "No.E-238621/694", "2025-01-12", [2], W),
    ("chandigarh_2025-04", "Chandigarh", "No. ST/(CPI)/2025-26/3376", "2025-09-03", [1], W),
    ("sikkim_2022-07", "Sikkim", "No. 29/DL", "2022-09-14", [1], W),
    ("jammu-kashmir_2022-10", "Jammu and Kashmir", "S.O. 513", "2022-10-12", [1], W),
    ("west-bengal_2025-07", "West Bengal", "No. 20/Stat/14/RW/24/2023/LCS/JLC", "2025-06-17", [1, 2], W),
    ("punjab_2025-03", "Punjab", "No. ST/8340", "2025-04-16", [2], W),
]
out = []
for i, s, t, d, p, u in O:
    b = (H / f"{i}.pdf").read_bytes()
    out.append(dict(id=i, state=s, title=t, signed=d, pages=p, source=u, sha256=hashlib.sha256(b).hexdigest()))
(H / "orders.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(len(out), "orders,", len({o["state"] for o in out}), "states,", sum(len(o["pages"]) for o in out), "rate pages")
