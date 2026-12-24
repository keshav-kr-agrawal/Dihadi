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
    # In force in 2026, and what came before
    ("haryana_2026-04", "Haryana", "2/25/26-2 Lab.", "2026-04-09", [1, 3], "https://www.sgcms.com/regulatory-updates/wp-content/uploads/2026/04/HAMWA2026Sep4.pdf"),
    ("meghalaya_2026-10", "Meghalaya", "LE&SD.9/2023/Pt/33", "2026-10-08", [1], "https://www.sgcms.com/regulatory-updates/wp-content/uploads/2026/10/Meghalaya_-Revised-Minimum-Wages-Rates-effective-from-1st-October2026.pdf"),
    ("meghalaya_2026-04", "Meghalaya", "LE&SD.9/2023/Pt/26", "2026-05-01", [1], "https://www.simpliance.in/download/file/dXBsb2Fkcy9nb3Z0bm90aWZpY2F0aW9uL01lZ2hhbGF5YSBNaW5pbXVtIFdhZ2VzIE5vdGlmaWNhdGlvbiAoQXByIDIwMjYpLnBkZg=="),
    ("andaman_2026-07", "Andaman and Nicobar Islands", "229", "2026-06-29", [1], "https://labour.and.nic.in/webPages/pdf/Minimum_wage_w.e.f%2001-07-2026.pdf"),
    ("andaman_2026-01", "Andaman and Nicobar Islands", "473", "2025-12-19", [1], "https://labour.and.nic.in/webPages/pdf/MWJan2026.pdf"),
    ("odisha_2026-10", "Odisha", "8393/LC", "2026-10-08", [3], "https://ascent-hr.com/wp-content/uploads/2026/10/Odisha_MW_OCT26.pdf"),
    ("odisha_2026-04", "Odisha", "3920", "2026-05-01", [3], "https://ascent-hr.com/wp-content/uploads/2026/07/OdishaApril2026.pdf"),
    ("punjab_2026-05", "Punjab", "Labour-Lab0MIWA/1/2021-4L(260032)/166", "2026-05-01", [1], "https://ascent-hr.com/wp-content/uploads/2026/05/Revision-of-Minimum-wages-Notification-01.05.2026.pdf"),
    ("punjab_2025-09", "Punjab", "ST/24110", "2025-12-24", [2], "https://ascent-hr.com/wp-content/uploads/2025/12/Minimum-Wages-in-Punjab-w-e-f-M-W-01-9-25-notification-issue-Dt-24-12-2025.pdf"),
    ("chandigarh_2026-04", "Chandigarh", "ST/(CPI)/2026-27/1980", "2026-09-07", [1], "https://ascent-hr.com/wp-content/uploads/2026/09/Chandigarh-Minimum-Wage-Latest.pdf"),
    ("chandigarh_2025-10", "Chandigarh", "ST/(CPI)/2025-26/4856", "2025-12-16", [1], "https://ascent-hr.com/wp-content/uploads/2025/12/M-W-01-10-2025-to-31-03-2026.pdf"),
    ("assam_2026-01", "Assam", "E-238621/703", "2026-06-17", [2], "https://labourcommissioner.assam.gov.in/sites/default/files/public_utility/VDA%20SchEmp%201-1-16.pdf"),
    ("assam_2025-06", "Assam", "E-238621/700", "2026-02-13", [2], "https://labour.assam.gov.in/sites/default/files/public_utility/VDA%20for%20Scheduled%20Employment%20w.e.f%2001-06-2025.pdf"),
    ("west-bengal_2026-07", "West Bengal", "30/Stat/14/RW/24/2023/LCS/JLC", "2026-06-22", [1], "https://simpliance.in/download/file/dXBsb2Fkcy9nb3Z0bm90aWZpY2F0aW9uL1RoZSBXZXN0IEJlbmdhbCBNaW5pbXVtIFdhZ2VzIE5vdGlmaWNhdGlvbiAoSnVsIDIwMjYpLnBkZg=="),
    ("west-bengal_2026-01", "West Bengal", "07/Stat/14/RW/24/2023/LCS/JLC", "2026-01-09", [1], "https://simpliance.in/download/file/dXBsb2Fkcy9nb3Z0bm90aWZpY2F0aW9uL1RoZSBXZXN0IEJlbmdhbCBNaW5pbXVtIFdhZ2VzIE5vdGlmaWNhdGlvbiAoSmFuIDIwMjYpLnBkZg=="),
    ("dadra-daman_2026-04", "Dadra and Nagar Haveli and Daman and Diu", "LE/LI/DMN/MWA-3(II)/2026/70", "2026-04-30", [1], "https://cdnbbsr.s3waas.gov.in/s371e09b16e21f7b6919bbfc43f6a5b2f0/uploads/2026/05/2026050512932262.pdf"),
    ("central_2026-10", "Central", "6/1/2026-VDA", "2026-09-30", [1, 5], "https://www.staffnews.in/wp-content/uploads/2026/10/VDA-orders-October-2026-1pdf-9791964ced2b51542c85580f7aec897b-6.pdf"),
    ("central_2026-04", "Central", "1/6(1) to 1/6(7)/2025-LS-II", "2026-03-30", [1, 5], "https://www.staffnews.in/wp-content/uploads/2026/04/VDA-01-04-2026-mygov_17748804861.pdf"),
    ("central_2025-10", "Central", "1/6(1) to 1/6(7)/2025-LS-II", "2025-09-25", [1, 3], "https://www.staffnews.in/wp-content/uploads/2025/10/VDA-01-10-2025-mygov_17588918771.pdf"),
    ("central_2025-04", "Central", "1/6(1) to 1/6(7)/2025-LS-II", "2025-03-28", [1, 3], "https://www.staffnews.in/wp-content/uploads/2025/05/mygov_17431496131.pdf"),
    ("central_2024-10", "Central", "1/27(1) to 1/27(7)/2024-LS-II", "2024-09-25", [1, 3], "https://www.staffnews.in/wp-content/uploads/2024/09/VDA-25-09-2024-mygov_17272659741.pdf"),
    ("central_2024-04", "Central", "1/7(1) to 1/7(7)", "2024-04-01", [1, 3], "https://www.staffnews.in/wp-content/uploads/2024/04/VDA-Order-April-2024.pdf"),
]
out = []
for i, s, t, d, p, u in O:
    b = (H / f"{i}.pdf").read_bytes()
    out.append(dict(id=i, state=s, title=t, signed=d, pages=p, source=u, sha256=hashlib.sha256(b).hexdigest()))
(H / "orders.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(len(out), "orders,", len({o["state"] for o in out}), "states,", sum(len(o["pages"]) for o in out), "rate pages")
