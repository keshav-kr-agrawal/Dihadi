"""Labels read by eye from the page images, one line per printed row. Run to rebuild facts.json.

Rows are (category, label, base, da, month, day). None means the page does not print it.
"""
import json
import pathlib

F = []


def add(doc, page, state, eff, rows, base_date=None, scope="", zone="", table=0, period="month"):
    for cat, label, base, da, month, day in rows:
        F.append(dict(doc=doc, page=page, table=table, state=state, category=cat, label=label, scope=scope, zone=zone,
                      effective=eff, base=base, base_date=base_date, base_period=period, da=da, month=month, day=day))


W = [("unskilled", "Un-skilled"), ("semi-skilled", "Semi-skilled"), ("skilled", "Skilled")]
C = [("non-matriculate", "Non matriculate"), ("matriculate", "Matriculate but not graduate"), ("graduate", "Graduate and above")]


def delhi(doc, page, eff, base_date, rows, who=W, table=0):
    add(doc, page, "Delhi", eff, [(k, l, *r) for (k, l), r in zip(who, rows)], base_date, table=table)


# Delhi, newest first
delhi("delhi_2025-04", 1, "2025-04-01", "2024-10-01", [(18066, 390, 18456, 710), (19929, 442, 20371, 784), (21917, 494, 22411, 862)])
delhi("delhi_2025-04", 1, "2025-04-01", "2024-10-01", [(19929, 442, 20371, 784), (21917, 494, 22411, 862), (23836, 520, 24356, 937)], C, 1)
delhi("delhi_2024-10", 1, "2024-10-01", "2024-04-01", [(17988, 78, 18066, 695), (19825, 104, 19929, 767), (21813, 104, 21917, 843)])
# The page prints 21,927 for matriculates. The sum and the April 2025 order both say 21,917.
delhi("delhi_2024-10", 2, "2024-10-01", "2024-04-01", [(19825, 104, 19929, 767), (21813, 104, 21927, 843), (23732, 104, 23836, 917)], C)
delhi("delhi_2024-04", 1, "2024-04-01", "2023-10-01", [(17494, 494, 17988, 692), (19279, 546, 19825, 763), (21215, 598, 21813, 839)])
delhi("delhi_2024-04", 1, "2024-04-01", "2023-10-01", [(19279, 546, 19825, 763), (21215, 598, 21813, 839), (23082, 650, 23732, 913)], C, 1)
delhi("delhi_2023-10", 1, "2023-10-01", "2023-04-01", [(17234, 260, 17494, 673), (18993, 286, 19279, 742), (20903, 312, 21215, 816)])
delhi("delhi_2023-10", 1, "2023-10-01", "2023-04-01", [(18993, 286, 19279, 742), (20903, 312, 21215, 816), (22744, 338, 23082, 888)], C, 1)
delhi("delhi_2023-04", 1, "2023-04-01", "2022-10-01", [(16792, 442, 17234, 663), (18499, 494, 18993, 731), (20357, 546, 20903, 804)])
delhi("delhi_2023-04", 1, "2023-04-01", "2022-10-01", [(18499, 494, 18993, 731), (20357, 546, 20903, 804), (22146, 598, 22744, 875)], C, 1)
delhi("delhi_2022-04", 1, "2022-04-01", "2021-10-01", [(16064, 442, 16506, 635), (17693, 494, 18187, 700), (19473, 546, 20019, 770)])
delhi("delhi_2022-04", 1, "2022-04-01", "2021-10-01", [(17693, 494, 18187, 700), (19473, 546, 20019, 770), (21184, 572, 21756, 837)], C, 1)
delhi("delhi_2021-10", 1, "2021-10-01", "2021-04-01", [(15908, 156, 16064, 618), (17537, 156, 17693, 681), (19291, 182, 19473, 749)])
delhi("delhi_2021-10", 2, "2021-10-01", "2021-04-01", [(17537, 156, 17693, 681), (19291, 182, 19473, 749), (20976, 208, 21184, 815)], C)
delhi("delhi_2021-04", 1, "2021-04-01", "2020-10-01", [(15492, 416, 15908, 612), (17069, 468, 17537, 675), (18797, 494, 19291, 742)])
delhi("delhi_2021-04", 2, "2021-04-01", "2020-10-01", [(17069, 468, 17537, 675), (18797, 494, 19291, 742), (20430, 546, 20976, 807)], C)
delhi("delhi_2020-10", 1, "2020-04-01", "2019-10-22", [(14842, 468, 15310, 589), (16341, 520, 16861, 649), (17991, 572, 18563, 714)])
delhi("delhi_2020-10", 1, "2020-10-01", "2020-04-01", [(15310, 182, 15492, 596), (16861, 208, 17069, 657), (18563, 234, 18797, 723)])
delhi("delhi_2020-10", 1, "2020-04-01", "2019-10-22", [(16341, 520, 16861, 649), (17991, 572, 18563, 714), (19572, 624, 20196, 777)], C, 1)
delhi("delhi_2020-10", 1, "2020-10-01", "2020-04-01", [(16861, 208, 17069, 657), (18563, 234, 18797, 723), (20196, 234, 20430, 786)], C, 1)

for (k, l), v in zip([("unskilled", "Unskilled"), ("semi-skilled", "Semi-Skilled/Unskilled Supervisory"), ("skilled", "Skilled/Clerical"), ("highly skilled", "Highly Skilled")], [647, 728, 851, 934]):
    add("andaman_2025-07", 1, "Andaman and Nicobar Islands", "2025-07-01", [(k, l, None, None, None, v)])

add("odisha_2025-04", 1, "Odisha", "2025-04-01", [
    ("unskilled", "Unskilled", 450, 12, None, 462), ("semi-skilled", "Semi skilled", 500, 12, None, 512),
    ("skilled", "Skilled", 550, 12, None, 562), ("highly skilled", "Highly Skilled", 600, 12, None, 612)], "2024-07-18", period="day")

for scope, v in [("Casual/ Muster Roll Employees", (420, 460, 570, 730)), ("Roads & Building Operations", (420, 460, 570, 730)),
                 ("Employment in Registered Factories not elsewhere classified", (420, 460, 570, 730)), ("Public Motor Transport Employees", (380, 420, 460, 510))]:
    add("mizoram_2023-04", 1, "Mizoram", "2023-04-01", [(k, l, None, None, None, d) for (k, l), d in zip(
        [("unskilled", "UNSKILLED"), ("semi-skilled", "SEMI SKILLED"), ("skilled ii", "SKILLED-II"), ("skilled i", "SKILLED-I")], v)], scope=scope)

add("nagaland_2019-06", 2, "Nagaland", "2019-06-14", [("unskilled", "Unskilled", None, None, 5280, 176), ("semi-skilled", "Semi-Skilled", None, None, 6300, 210), ("skilled", "Skilled", None, None, 7050, 235)])

# Assam prints the basic wage per day, so 240 is a trap: the wage due is the monthly total.
add("assam_2024-06", 2, "Assam", "2024-06-01", [
    ("unskilled", "Unskilled workers", 7200, 2938.75, 10138.75, None), ("semi-skilled", "Semi Skilled/ unskilled Supervisory", 8400, 3385.35, 11785.35, None),
    ("skilled", "Skilled Workers/Clerical Workers", 10500, 4232.64, 14732.64, None), ("highly skilled", "Highly skilled Workers", 13500, 5441.28, 18941.28, None)])

CH = [("unskilled", "Un-skilled", 14142, 544, 14394, 554), ("semi-skilled ii", "Semi-Skilled-II", 14292, 550, 14544, 559), ("semi-skilled i", "Semi-Skilled-I", 14392, 554, 14644, 563),
      ("skilled ii", "Skilled-II", 14592, 561, 14844, 571), ("skilled i", "Skilled-I", 14817, 570, 15069, 580), ("highly skilled", "Highly Skilled", 15217, 585, 15469, 595),
      ("class iii", "Class III (Staff)", 14417, 555, 14669, 564), ("class ii", "Class-II (Staff)", 14567, 560, 14819, 570), ("class i", "Class I (Staff)", 14927, 574, 15179, 584)]
add("chandigarh_2025-04", 1, "Chandigarh", "2025-04-01", [(k, l, None, None, m, d) for k, l, _, _, m, d in CH])
add("chandigarh_2025-04", 1, "Chandigarh", "2024-10-01", [(k, l, None, None, m, d) for k, l, m, d, _, _ in CH])

add("sikkim_2022-07", 1, "Sikkim", "2022-07-11", [("unskilled", "Unskilled", None, None, None, 500), ("semi-skilled", "Semi-skilled", None, None, None, 520), ("skilled", "Skilled", None, None, None, 535), ("highly skilled", "Highly-skilled", None, None, None, 565)])

SK = [("unskilled", "Unskilled"), ("semi-skilled", "Semi-skilled"), ("skilled", "Skilled"), ("highly skilled", "Highly Skilled")]
add("jammu-kashmir_2022-10", 1, "Jammu and Kashmir", "2022-10-17", [(k, l, None, None, None, v) for (k, l), v in zip(SK, (311, 400, 483, 552))])

WB_A, WB_B = [(10329, 397), (11363, 437), (12499, 481), (13748, 529)], [(9760, 375), (10733, 413), (11807, 454), (12990, 500)]
for page, scopes in [(1, ["Any establishment in which manufacturing activity is carried out", "Automobile Engineering Repairing Workshops & Garages", "Beverage Manufacturing & Vending Establishments"]),
                     (2, ["Biscuit Manufacturing", "Bottling and Packaging Industry", "Clinical Establishments including Pathological Laboratories and Diagnostic Centres", "Confectionery and Sweets Manufacturing"])]:
    for s in scopes:
        n = 1 if s.startswith("Any") else 3 if s.startswith("Beverage") else 4  # the last one runs on to the next page
        for z, v in (("Zone A", WB_A), ("Zone B", WB_B)):
            add("west-bengal_2025-07", page, "West Bengal", "2025-07-01", [(k, l, None, None, m, d) for (k, l), (m, d) in list(zip(SK, v))[:n]], scope=s, zone=z)

for eff, v in [("2025-03-01", [(11389.64, 438.06), (12169.64, 468.06), (13066.64, 502.56), (14098.64, 542.25)]), ("2024-09-01", [(10996.04, 422.92), (11776.04, 452.92), (12673.04, 487.42), (13705.04, 527.11)]),
               ("2013-09-01", [(6247.75, 240.64), (7027.75, 270.64), (7924.75, 305.14), (8956.75, 344.84)])]:
    add("punjab_2025-03", 2, "Punjab", eff, [(k, l, None, None, m, d) for (k, l), (m, d) in zip(SK, v)])

if __name__ == "__main__":
    bad = 0
    prev = {(f["state"], f["category"], f["scope"], f["effective"]): f for f in F}
    for f in F:
        t = f["month"] if f["base_period"] == "month" else f["day"]
        if f["base"] and f["da"] and f["base"] + f["da"] != t:
            bad += 1; print("step", f)
        if f["month"] and f["day"] and min(abs(f["month"] / d - f["day"]) for d in (26, 30)) > 1:
            bad += 1; print("day", f)
        p = prev.get((f["state"], f["category"], f["scope"], f["base_date"]))
        if p and f["base"] and p["month"] and p["month"] != f["base"]:
            bad += 1; print("chain", p["month"], f)
    pathlib.Path(__file__).with_name("facts.json").write_text(json.dumps(F, indent=0, ensure_ascii=False))
    print(len(F), "rows from", len({f["doc"] for f in F}), "orders;", bad, "disagree with the orders' own arithmetic")
