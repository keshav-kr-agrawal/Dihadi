# Fifth set: how it was collected and labelled

14 orders, 23 rate pages, 264 records (651 figures). All qualifying rows on the chosen pages are labelled; no page was labelled only in part.

## Where the orders came from
Media listings of two Indian compliance sites that repost official PDFs (ascent-hr.com, lexplosion.in), the Goa labour site, comply4hr.com and simpliance.in. 264 PDF links listed, 165 links tried, 159 files saved. Each chosen file is an official order or circular, except where noted below. State labour sites of Gujarat, Haryana, Rajasthan, UP, Bihar, Jharkhand, Chhattisgarh, Himachal and Karnataka did not answer; Telangana refused.

## Chosen
goa_2023-08, gujarat_2023-04, gujarat-contract_2024-04, haryana_2024-01, bihar_2026-10, uttar-pradesh_2024-04, madhya-pradesh_2024-04, maharashtra_2023-07, maharashtra-seepz_2026-01, odisha_2023-10, punjab_2024-03, west-bengal_2025-01, meghalaya_2024-04, andaman_2024-01.

- Trimmed (first pages kept, not re-rendered): goa (4 of 68 pages), gujarat_2023-04 (2 of 22), maharashtra_2023-07 (3 of 17).
- madhya-pradesh_2024-04: the order of 13-03-2024 is pages 3-5 of a PDF that opens with a later covering letter. orders5.json first listed page 1 under "also"; removed after STEP1 because page 3 carries the date and page 1 carries the later letter's date.
- punjab_2024-03: all inner pages sideways. "turn": 270 means rotate the image 270 degrees CLOCKWISE (= 90 anticlockwise). Page 3 is Punjabi (class names also in English), page 8 is the English copy.
- bihar_2026-10 page 16 and maharashtra-seepz page 3 are the English copies of the Hindi tables; "lang" gives only the main language.
- west-bengal_2025-01: the site names the file "jan-2024", but the circular is dated 04-12-2024 for 1 Jan to 30 Jun 2025.
- maharashtra_2023-07 has no scan noise but its text is drawn as outlines, so there is no text layer.

## Found and rejected
| order | reason |
|---|---|
| Goa allowance orders Oct 2019, Apr 2023, Oct 2024, Apr 2025, Apr 2026, Oct 2026 (opened: 2019, 2026) | one allowance for everybody, no table by class |
| Goa gazette May 2016 | by class, but same layout as Goa 2023; one Goa order kept |
| Gujarat allowance orders Apr 2024 (general), Oct 2026 | allowance only, no classes |
| Gujarat contract labour Apr 2026 | same circular and same table as the 2024 one chosen |
| Puducherry Sep 2024 | job names only |
| Tamil Nadu hospitals Jun 2025, Kerala photography Jan 2026 | groups of job names, not classes |
| Kerala monthly allowance orders | not downloaded; Kerala fixes wages by job name |
| Uttarakhand Apr 2026 | one allowance for all classes, no rates |
| Uttarakhand Aug 2022 (engineering) | bundled with other orders; faint; dates and allowance only partly by class. By class, could be used later |
| Jharkhand Oct 2023 | allowance rates listed as items (a)-(d), classes not named on the pages seen |
| Jharkhand Apr 2026 | by class, official, usable; left out because the layout is the one already held twice (2025-10, 2026-10) |
| Dadra and Nagar Haveli and Daman and Diu Apr 2023 / Apr 2024 | by class, usable; left out at the limit of 14 (a 2026-04 order from there is already held) |
| Bihar Sep 2022 | headed as a draft form of the notification |
| Rajasthan Aug 2023 | draft inviting objections, not an order |
| Andhra Pradesh Apr 2023, Apr 2024 | price index numbers only |
| Telangana Oct 2023 | press note, index points only |
| Telangana shops, Oct 2024 | job names only |
| Karnataka shops 2026-27 (ascent-hr) | a company's summary, not the order |
| Himachal Apr 2024 | by class, typed, usable; same layout as the 2025-04 order already held |
| Chandigarh Apr 2026, Mizoram 2023 | already held |
| Punjab Mar 2025 | already held |
| Odisha Apr 2026 (Odia + English) | already held (odisha_2026-04) |

Downloaded but not opened, so neither accepted nor judged: other years from Assam, Bihar, Central, Chandigarh, Chhattisgarh, Delhi, Haryana, Karnataka, Madhya Pradesh, Maharashtra, Manipur, Meghalaya, Odisha, Punjab, Tripura, UP, West Bengal.
"Similar layout to one already held" was used as a reason to leave some out (to widen variety); no order was left out for being hard to read, except that the Uttarakhand 2022 bundle was passed over partly for faintness.

## Labelling choices that a scorer should know
1. Earlier rates printed beside the new ones are labelled as their own records with their own start date (as the example file does for UP): haryana 2023-07-01, UP 2023-10-01, odisha 2023-04-01, bihar 2022-09-01, punjab 2013-09-01 / 2023-03-01 / 2023-09-01. The example file does NOT do this for haryana_2025-07 or the earlier Bihar orders. To score only the new rates, drop records whose date is older than the order's.
2. haryana, bihar, odisha: base = the previous total and da = the new increase, because the page adds these two to get the new total (same as the example file). Haryana's oldest column "मूल वेतन" (7600.00 ...) is NOT used as base; it is arguably the literal basic wage. Bihar's undated "before 01.10.2026" column is only used as base.
3. maharashtra-seepz: month = the row printed "Total / कुल" (basic + special allowance). The page has a further row "Minimum Wages" = Total + 5% house rent: gem 16779 / 15021 / 14411, shops 16309 / 15494 / 14617, electronics 13962 / 13437 / 12912 (skilled / semi / unskilled). A reader giving those is not wrong. The order's own sum is off for gem semi-skilled (14820 + 741 = 15561, printed 15021, in both languages).
4. gujarat-contract_2024-04: page 1 prints daily BASIC rates "in force from 24-04-2023"; that is the date labelled. The Rs 35.00 a day allowance from 01-04-2024 is on page 2 only, so da is null. A reader giving 2024-04-01 is taking the date from page 2 / the order.
5. gujarat_2023-04: table says "Rates payable per day", page 1 calls the same column basic rates. Labelled as day, base null. base = same figure is equally defensible.
6. goa: "basic wages per day", so base is filled and day is null. The Rs 105 allowance is printed in the text of page 4 only, so da = 105 only there. Start date = gazette publication, 11 Aug 2023 ("effective from the date of publication"). The kind of work (shops and commercial establishments) is printed only on page 1; zone names only on page 2.
7. meghalaya: the table heading says "w.e.f. 1st October, 2023" but the line below and the text say 1 April 2024, and page 1 is a correction saying so. Labelled 2024-04-01.
8. bihar page 16: title misprints 01.10.2025; columns and note say 01.10.2026. Labelled 2026-10-01.
9. haryana clerical "below matric": day printed 411.17, though 11470.41 / 26 = 441.17. Labelled as printed.
10. madhya-pradesh: day = the rounded daily rate in the last column (as in the example file); the unrounded one is beside it. The general table's scope is "67 अनुसूचित नियोजन"; the example file leaves the matching table's scope empty. In the printing-press table "अकुशल" and "उच्च कुशल" stand under the clerical heading but are labelled as plain classes.
11. andaman: "Semi-Skilled / Un-skilled Supervisory" labelled semi-skilled, "Skilled / Clerical" labelled skilled.
12. west-bengal page 2 and maharashtra-seepz page 2 do not repeat the start date (west-bengal page 2 also not the zone names); both come from page 1.
13. Rows skipped as other kinds: goa Clerical (A) 528 / 523; madhya-pradesh printing-press clerical grade one 14519 / 558 and grade two 12796 / 492; madhya-pradesh slate-pencil rows with job names; haryana steno, assistants, data entry, drivers, guards; punjab staff and farm tables (other pages); UP brick-kiln piece rates (the kiln table's unskilled and skilled rows only point back to the main table).
14. uttar-pradesh skilled base read as 7085 on a soft photograph; the sum 7085 + 6035 = 13120 agrees.

## Second pass
Every labelled figure was looked at again from a new, closer crop. Corrections: 0. Both looks were by the same reader, the second knowing the first answer, so it is a check and not an independent reading. Sums (base + da = total) hold on every record that has them; month / 26 or / 30 matches day everywhere but item 9.
Six pages have a text layer (goa 2-4, gujarat_2023-04 2, madhya-pradesh 3-4). Afterwards every labelled figure on them was searched for in that layer: all were there. The other 17 pages have none, so nothing could be compared.
