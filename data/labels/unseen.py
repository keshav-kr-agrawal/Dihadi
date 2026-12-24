"""Labels for orders that were not used while the table code was written. Read by eye from the page images,
before any reader had seen these pages. Run to rebuild unseen.json.

Rows are (category, base, da, month, day). None means the page does not print it as one figure.
"""
import json
import pathlib

F = []
U, S, K, H = "unskilled", "semi-skilled", "skilled", "highly skilled"
WORK = "Construction or Maintenance of Roads"


def add(doc, page, eff, rows, scope="", zone="", period="month"):
    for cat, base, da, month, day in rows:
        F.append(dict(doc=doc, page=page, category=cat, scope=scope, zone=zone, effective=eff, base=base, base_period=period, da=da, month=month, day=day))


# English. The new allowance on this Assam order is printed in two parts, so there is no single figure for it.
add("assam_2024-12", 2, "2024-12-01", [(U, 7200, None, 10343.95, None), (S, 8400, None, 12024.75, None), (K, 10500, None, 15031.89, None), (H, 13500, None, 19326.03, None)])
add("assam-contract_2025-01", 1, "2025-01-01", [(H, 13800, 7412, 21212, 707), (K, 11100, 5962, 17062, 569), (K, 10500, 5640, 16140, 538), (S, 8700, 4673, 13373, 446), (U, 7500, 4028, 11528, 384)])
add("assam-contract_2025-07", 1, "2025-07-01", [(H, 13800, 7440, 21240, 708), (K, 11100, 5970, 17070, 569), (K, 10500, 5670, 16170, 539), (S, 8700, 4680, 13380, 446), (U, 7500, 4050, 11550, 385)])
D = [U, S, K, "non-matriculate", "matriculate", "graduate"]
add("delhi_2019-10", 2, "2019-04-01", [(c, *r, None) for c, r in zip(D, [(14000, 468, 14468), (15400, 520, 15920), (16962, 546, 17508), (15400, 520, 15920), (16962, 546, 17508), (18462, 598, 19060)])])
add("delhi_2019-10", 2, "2019-10-01", [(c, *r) for c, r in zip(D, [(14468, 338, 14806, 569), (15920, 364, 16284, 626), (17508, 416, 17924, 689), (15920, 364, 16284, 626), (17508, 416, 17924, 689), (19060, 462, 19522, 751)])])
add("delhi_2018-10", 1, "2018-10-01", [(c, b, None, m, d) for c, (b, m, d) in zip(D, [(13350, 14000, 538), (14698, 15400, 592), (16182, 16962, 652), (14698, 15400, 592), (16182, 16962, 652), (17604, 18462, 710)])])
for z, v in (("Area I", (200, 210, 220)), ("Area II", (220, 230, 240))):
    add("arunachal_2016-04", 2, "2016-04-01", [(c, None, None, d * 30, d) for c, d in zip((U, S, K), v)], zone=z)
add("meghalaya_2025-04", 3, "2025-04-01", [(U, 525, 16, None, 541), (S, 565, 18, None, 583), (K, 605, 19, None, 624), (H, 645, 20, None, 665)], period="day")
for p, w in ((4, "Agriculture"), (5, WORK), (6, "Public Motor Transport")):
    add("manipur_2025-02", p, "2025-02-27", [(K, None, None, 14400, 480), (S, None, None, 13200, 440), (U, None, None, 12000, 400)], scope=w)
add("tripura_2025-10", 1, "2025-10-01", [(K, 8739, None, 9828, None), (S, 7814, None, 8787, None), (U, 7123, None, 8010, None)], scope="Shops and Establishments")
add("tripura_2025-10", 7, "2025-10-01", [(H, 447, None, None, 503), (K, 391, None, None, 440), (S, 336, None, None, 378), (U, 292, None, None, 328)], scope=WORK, period="day")
add("himachal_2025-04", 3, "2025-04-01", [(U, None, None, 12750, 425), (S, None, None, 13560, 452)], scope=WORK)
add("himachal_2025-04", 4, "2025-04-01", [(K, None, None, 14790, 493), (H, None, None, 17640, 588)], scope=WORK)
add("mizoram_1999-11", 1, "1999-11-23", [(U, None, None, None, 70), (S, None, None, None, 80)])
add("mizoram_1999-11", 2, "1999-11-23", [("skilled ii", None, None, None, 90), ("skilled i", None, None, None, 105)])

# Jharkhand prints the same rates twice, in Hindi (pages 7 to 9) and in English (14 to 16): two kinds of work, three areas.
J = {("Area A", "क"): [(468, 34, 502), (491, 36, 527), (647, 47, 694), (746, 54, 800), (12168, 882, 13050), (12766, 926, 13692), (16822, 1220, 18042), (19396, 1406, 20802)],
     ("Area A", "ख"): [(446, 32, 478), (468, 34, 502), (616, 45, 661), (711, 52, 763), (11596, 841, 12437), (12168, 882, 13050), (16016, 1161, 17177), (18486, 1340, 19826)],
     ("Area B", "क"): [(446, 32, 478), (468, 34, 502), (617, 45, 662), (712, 52, 764), (11596, 841, 12437), (12168, 882, 13050), (16042, 1163, 17205), (18512, 1342, 19854)],
     ("Area B", "ख"): [(425, 31, 456), (446, 32, 478), (588, 43, 631), (678, 49, 727), (11050, 801, 11851), (11596, 841, 12437), (15288, 1108, 16396), (17628, 1278, 18906)],
     ("Area C", "क"): [(425, 31, 456), (446, 32, 478), (588, 43, 631), (678, 49, 727), (11050, 801, 11851), (11596, 841, 12437), (15288, 1108, 16396), (17628, 1278, 18906)],
     ("Area C", "ख"): [(405, 29, 434), (425, 31, 456), (560, 41, 601), (646, 47, 693), (10530, 763, 11293), (11050, 801, 11851), (14560, 1056, 15616), (16796, 1218, 18014)]}
for (z, w), v in J.items():
    for p in ("ABC".index(z[-1]) + 14, "ABC".index(z[-1]) + 7):
        add("jharkhand_2025-10", p, "2025-10-01", [(c, b, d, None, t) for c, (b, d, t) in zip((U, S, K, H), v[:4])], w, z, "day")
        add("jharkhand_2025-10", p, "2025-10-01", [(c, b, d, t, None) for c, (b, d, t) in zip((U, S, K, H), v[4:])], w, z)

# Hindi, used to write the Hindi part of the code
SA, SB, KA, KB = "semi-skilled a", "semi-skilled b", "skilled a", "skilled b"
add("haryana_2025-07", 2, "2025-07-01", [(U, 11257.12, 17.48, 11274.60, 433.64), (SA, 11819.94, 18.35, 11838.29, 455.32), (SB, 12410.91, 19.27, 12430.18, 478.08), (KA, 13031.47, 20.24, 13051.71, 501.99), (KB, 13683.06, 21.25, 13704.31, 527.09), (H, 14367.21, 22.31, 14389.52, 553.44)])
add("uttar-pradesh_2025-10", 1, "2025-10-01", [(U, 5750, 5271, 11021, 423.88), (S, 6325, 5798, 12123, 466.26), (K, 7085, 6495, 13580, 522.30)])
add("uttar-pradesh_2025-10", 1, "2025-04-01", [(U, None, None, 10994.21, None), (S, None, None, 12093.63, None), (K, None, None, 13546.78, None)])

# Hindi, kept apart until that code was finished
for z, v in (("एक लाख", (12539, 13280, 14023, 15275, 14340)), ("शेष", (12391, 13110, 13838, 15035, 14139))):
    add("uttarakhand_2024-04", 1, "2024-04-01", [(c, None, None, m, None) for c, m in zip((U, S, K, "clerical i", "clerical ii"), v)], zone=z)
add("bihar_2025-10", 4, "2025-10-01", [(U, 424, 4, None, 428), (S, 440, 4, None, 444), (K, 536, 5, None, 541), (H, 654, 6, None, 660)], period="day")
add("madhya-pradesh_2025-10", 7, "2025-04-01", [(U, 6500, 4000, 10500, 404), (S, 7057, 4300, 11357, 437), (K, 8435, 4300, 12735, 490), (H, 9735, 4300, 14035, 540)])
add("madhya-pradesh_2025-10", 7, "2025-10-01", [(U, 6500, 4025, 10525, 405), (S, 7057, 4325, 11382, 438), (K, 8435, 4325, 12760, 491), (H, 9735, 4325, 14060, 541)])
add("madhya-pradesh_2025-10", 11, "2025-04-01", [(U, 9575, 2550, 12125, 466), (S, 10571, 2550, 13121, 505), (K, 12294, 2550, 14844, 571), (H, 13919, 2550, 16469, 633)])
add("madhya-pradesh_2025-10", 11, "2025-10-01", [(U, 9575, 2575, 12150, 467), (S, 10571, 2575, 13146, 506), (K, 12294, 2575, 14869, 572), (H, 13919, 2575, 16494, 634)])
for e in ("2025-04-01", "2025-10-01"):
    add("chhattisgarh_2025-10", 4, e, [(U, 6900, 2280, 9180, 306)], scope="कृषि")
    for i, z in enumerate("ABC"):
        add("chhattisgarh_2025-10", 13, e, [(c, b - 260 * i, 2856, b - 260 * i + 2856, d - 10 * i) for c, b, d in ((U, 8320, 430), (S, 8970, 455), (K, 9750, 485), (H, 10530, 515))], zone=f"Zone {z}")
add("rajasthan_2023-01", 3, "2023-01-01", [(U, None, None, 7410, 285)])
add("rajasthan_2023-01", 4, "2023-01-01", [(S, None, None, 7722, 297), (K, None, None, 8034, 309)])
add("rajasthan_2023-01", 5, "2023-01-01", [(H, None, None, 9334, 359)])

# Second blind test. Labelled after the rules had been corrected on everything above, and before any reader saw these.
AP, V = "andhra-pradesh_2025-04", 8710
for z, v in (("Zone I", (4520, 4102, 3886, 3700)), ("Zone II", (4302, 3886, 3757, 3370))):
    add(AP, 18, "2025-04-01", [(c, b, V, b + V, None) for c, b in zip((K, S + " a", S + " b", U), v)], scope="Shops and Commercial Establishments", zone=z)
add(AP, 20, "2025-04-01", [(K, 4938, V, 13648, None), (S, 4102, V, 12812, None), (U, 3370, V, 12080, None)], scope="Construction")
add(AP, 22, "2025-04-01", [(H, 6050, 8438, 14488, None), (K, 4783, 8438, 13221, None), (K, 4456, 8438, 12894, None), (K, 4265, 8438, 12703, None), (S, 3734, 8438, 12172, None), (U, 3263, 8438, 11701, None)], scope="Metal Foundries")
add(AP, 23, "2025-04-01", [(H, 10322, 12624, 22946, None), (K, 8322, 10182, 18504, None), (S, 6822, 8364, 15186, None), (U, 5822, 7117, 12939, None)], scope="Factory")
for i, z in enumerate(("Zone I", "Zone II", "Zone III")):
    add("telangana_2026-06", 2, "2026-06-01", [(c, None, None, m - 1000 * i, None) for c, m in ((U, 16000), (S, 17000), (K, 18500), (H, 20000))], zone=z)
TR = "tripura_2026-10"  # two allowances are printed, the previous and the present one, so neither is labelled
add(TR, 1, "2026-10-01", [(K, 8739, None, 9959, None), (S, 7814, None, 8905, None), (U, 7123, None, 8118, None)], scope="Shops and Establishments")
add(TR, 8, "2026-10-01", [(K, 11797, None, 13444, None), (S, 10721, None, 12191, None), (U, 10032, None, 11433, None)], scope="Private Security Guard")
add(TR, 15, "2026-10-01", [(K, 7836, None, 8930, None), (S, 7428, None, 8465, None), (U, 7021, None, 8002, None)], scope="Petrol Pump")
add(TR, 17, "2026-10-01", [(H, 19453, None, 22170, None), (K, 9323, None, 10625, None), (S, 8064, None, 9190, None), (U, 7829, None, 8922, None)], scope="Mechanical Workshops")
add(TR, 33, "2026-10-01", [(H, 447, None, None, 510), (K, 391, None, None, 446), (S, 336, None, None, 383), (U, 292, None, None, 333)], scope=WORK, period="day")
add("meghalaya_2026-10", 1, "2026-10-01", [(U, 525, 39, None, 564), (S, 565, 43, None, 608), (K, 605, 45, None, 650), (H, 645, 48, None, 693)], period="day")

for f in F:  # every printed sum must hold in the labels themselves
    t = f["month"] if f["base_period"] == "month" else f["day"]
    if f["base"] and f["da"]:
        assert abs(f["base"] + f["da"] - t) < 0.02, f
pathlib.Path(__file__).with_name("unseen.json").write_text("[\n" + ",\n".join(json.dumps(f, ensure_ascii=False) for f in F) + "\n]\n", encoding="utf-8")
print(len(F), "rows,", sum(f[k] is not None for f in F for k in ("base", "da", "month", "day")), "figures")
