# Dihadi

**A worker asks in Hindi whether their daily wage is below the government's rate. Dihadi finds the order, reads the rate off the scanned page, and marks the exact printed cell.**

> दिल्ली में मज़दूर हूँ, ₹600 रोज़ मिलते हैं
>
> **₹110 रोज़ कम मिल रहे हैं.** दिल्ली के आदेश में अकुशल काम की दर ₹710 रोज़ है, 1 अप्रैल 2025 से.

**[Try it on your phone](https://keshav-kr-agrawal.github.io/Dihadi/)** · **[Watch the film](docs/dihadi.mp4)** (1 min 51 s) · **[Read the two-page write-up](docs/writeup.pdf)**

![The phone page: speak, or choose three things, and get the answer with the printed cell enlarged](docs/phone.png)

## What we found

**Patram reads the figures. The danger is giving one to the wrong worker, and a second, different reader catches most of that.** In five blind tests, on orders our code had never seen, one wage in four was the wrong amount for the worker (26.7%). Giving a wage only when Docling's text also puts it beside the same class of worker brought that **down to 4.1%**, and kept 278 of the 445 right ones. Asking Patram itself a second time was the weaker guard:

| Of the 607 wages the frozen code gave | Given | Wrong amount | Right amounts kept | Right in everything |
|---|---|---|---|---|
| No check | 607 | 162 (26.7%) | 445 of 445 | 224 |
| Patram asked again: "whose wage is this?" | 265 | 42 (15.8%) | 223 of 445 | 112 |
| **Docling must agree** | 290 | **12 (4.1%)** | 278 of 445 | 171 |

"Right in everything" also asks for the area, the kind of work and the start date. **By that measure 171 of the 290 are right (59%)**: 33 name one of the three wrongly, often an old start date, and 74 leave one out. Docling cannot catch those, because the same code names them from either text. That is why Dihadi shows the page and asks the worker to look, and why it refuses when one description has two wages.

So `--file`, for an order nobody has checked, now asks Docling. Three more limits. We tried the Docling rule after the results of the other were known, though it has nothing to tune. The 162 wrong wages come from only 8 orders, 84 of them from one in Marathi: outside Marathi the shares are 15.6%, 4.0% and 3.5%, and drawing whole orders again and again puts the last two both somewhere between 0 and 11%, so there we cannot say which guard is better. And on layouts the code already knew, where in the fifth test no wage was wrong, both guards only cost: Docling held back 28 of 115 right wages, Patram 69.

- **Marathi is where Patram fails.** It read 149 of 423 Marathi figures, Docling 364. So Dihadi vouches for no rate on a new Marathi order.
- **A layout has to be learned once.** In the last test, other issues of orders from states the code knew: Patram read all 352 figures, 60.8% were placed right, and none of 115 rows had a wrong wage (Docling 47.7%, 9 of 107). States and kinds of order it had never seen: 2.0% placed.
- **Reading real scans:** 1,160 figures on 54 scanned pages of the blind tests, in Hindi, English, Punjabi, Kannada and Gujarati. Patram read 99.6%, Docling 96.4%, Qwen3-VL 77.4%, Tesseract 65.3%.
- **A changed digit:** reading well does not reveal it. The page's own sums do, when it prints them: they caught one altered digit on all 44 Delhi scans.

| | Patram 1.5 | Docling | Qwen3-VL 8B | Tesseract |
|---|---|---|---|---|
| Five blind tests, 2,056 figures: read | 86.4% | 94.9% | 74.4% | 69.2% |
| The same without the four Marathi pages, 1,633 figures: read | 99.7% | 97.2% | 83.7% | |
| The same 2,056 figures: placed right | 24.1% | 17.0% | 15.8% | no tables |
| Rows given a wrong wage in those tests | 162 of 609 (26.6%) | 90 of 443 (20.3%) | 90 of 396 (22.7%) | |
| One digit altered on each of 44 scans: caught by the page's own sums | 44 | 44 | | |
| Poor 700 px copies of 52 known pages: figures read | 98.1% | 91.0% | 60.7% | 8.8% |
| Public TableVQA-Bench, first 500: right answers from each reader's text | 64.8% | 62.2% | | |

"Placed right" means the right worker, area, date and column. The code was written on Patram's text, which helps Patram there; "read" does not depend on our code. Patram's text gives the most wages, right and wrong, and a larger share of its rows is wrong than of Docling's. On one Marathi page Patram repeated empty cells until it ran out of room, and on the other three it misread clear Devanagari digits, often १ as ९. The split by language was made after we saw where the wrong wages were. Our prompt did not hold Qwen back: with the short one its makers give for whole pages, it read 58.0% against 78.2% on the 72 blind pages it finished with both, often returning only an empty picture. Smaller pictures might help it: on pages we knew, it read 53.4% at full size and 74.8% when they were shrunk to 1,000 px, and in 39 of its 278 readings it ran into the length limit. A new layout needs a person to look at the marked cell, and Dihadi says so. The two-page [write-up](docs/writeup.pdf) has the rest, including what went wrong.

## What the page does

It works in Hindi, English, Bengali, Punjabi, Odia and Assamese, and answers from 57 orders already read, for 21 states and territories and the Centre, so it needs no GPU. It is made for a small, cheap phone: ask by speaking or by choosing three things, hear the answer read out, send it on WhatsApp. After the first visit it works without a connection, and pages already seen stay readable.

It asks instead of guessing: about pay by the hour, week or half day, about railway or mine work, which has rates of its own, and about the place when a state has several rates. When an order has ended and Dihadi does not have the newer one (Bihar, Chhattisgarh and Chandigarh today), it never says the pay is enough, and names the end date. When part of the pay is handed back, or one amount is for several people, it asks what one person keeps, and when money is cut it does not say the pay is enough. MGNREGA work, which has a wage of its own, gets no rate. Work that an order leaves out or gives a rate of its own, like brick kilns in Haryana or farm work in Punjab, gets no rate, only the page to look at. When an order is more than 200 days old, the page calls it the old order and says a newer rate may be out.

Minimum wage orders are mostly scans, mostly in English, and many states revise them twice a year. (Of the 113 pages we labelled, 85 are scans and 28 were typed. Every reader gets the picture, never the text inside a PDF.) All nine Delhi orders first collected, from 2020 to 2025, warn that a "case of tampering with the order has come to our notice". So Dihadi does two jobs: it reads the rate, and it checks the page before trusting it.

- **Reads** each order page with [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B).
- **Checks** the figures against the page's own sums (old rate + allowance = new rate, month ÷ 26 = day) and against the orders before and after it. A figure that fails is not vouched for.
- **Says so** when it has no order for a place or a date. It never guesses a rate, and it says "below the rate on this order", not "illegal".

### How well it understands questions

In Hindi, Hinglish and English, an AI model that had not seen the code wrote 390 questions in three rounds. Run once on frozen code, Dihadi understood 279, asked for a missing detail in 85 and misread 26. The third round was asked to be hard: old and new wages in one sentence, amounts taken back, "not in Patna, in Dhanbad". It alone gave 15 of the 26 misread. The rules were corrected after each round, and now read 384 of them right, ask in 5 and misread 1. That is not a blind score.

The four newer languages were tested with questions written, by another AI model, without sight of the word lists. In the first 100, the page understood 78, asked for a missing detail in 17 and misread 5. After fixes, in 80 new ones it understood 50, asked in 29 and misread 1. All 180 are now in `tests/test_languages.py`. The text in these languages was checked by an AI model, not yet by native speakers, and a phone may lack a voice for Odia or Assamese; then the page hides the Listen button.

Every page in the film is a real order or one of our altered test copies, and every frame is drawn by the code in `docs/video/`. The voices, sounds and music are synthetic, made with ElevenLabs.

## See the results

No GPU is needed. Every reading by the models is recorded in `recordings/`, and one command replays them and prints every table. The first run also downloads the public benchmark, about 140 MB.

```bash
pip install -r requirements.txt
```

```bash
python evaluate.py
```

<details><summary>All results, one row per test</summary>

| Test | Result | Blind? |
|---|---|---|
| 41 orders the code was written on, 1,171 figures in the right place | Patram 100%, Docling 86.6% | no |
| Unseen English orders, 320 figures. Three of the 12 looked like orders it knew, and all 62 of theirs were placed right | read 100%, placed 26.2% | yes |
| Unseen Hindi orders, 198 figures | read 100%, placed 3.0% | yes |
| Rules corrected on those, then the next issue of a known order, 34 figures | read 100%, placed 100% | yes |
| Rules corrected on those, then two new states, 75 figures | read 100%, placed 0%, no wrong wage given | yes |
| Rules corrected on those, then two more new states, 205 figures | read 100%, placed 12.7%, a wrong wage in 43 of 120 rows (Docling placed 0%, 0 of 4) | yes |
| Fourth test, 2026 orders. Hindi and English pages of six states it knows, 319 figures on 14 pages | Patram read 100%, placed 39.5%, a wrong wage in 27 of 97 rows. Docling 98.7%, 25.4%, 43 of 108 | yes |
| Fourth test, Marathi and Kannada, 254 figures on 4 pages | Patram read 38.2% (Marathi 41 of 198, Kannada 56 of 56), placed 0%, 0 of 1. Docling 78.0% (162 and 36), 0%, 13 of 38 | yes |
| Fifth test, other issues of orders from states it knows, 352 figures on 13 pages | Patram read 100%, placed 60.8%, a wrong wage in 0 of 115 rows. Docling 100%, 47.7%, 9 of 107. Qwen3-VL 80.4%, 31.5%, 0 of 68 | yes |
| Fifth test, states and kinds of order never seen, 299 figures on 10 pages, 225 of them in Marathi | Patram read 59.2%, placed 2.0%, a wrong wage in 84 of 116 rows, all 84 in the Marathi order. Docling 90.3%, 2.0%, 19 of 50. Qwen3-VL 56.9%, 0%, 49 of 60 | yes |
| Patram asked a second time about each of the 607 wages the frozen code gave in the blind tests (2 of the 609 have no cell to ask about): whose is it, and is it the whole wage? | Held back 120 of 162 wrong wages, and also 222 of 445 right ones. Of the 265 left, 42 are wrong. Without Marathi: 69 of 78 and 205 of 422 held back, 9 of 226 left are wrong. Shown only the heading and the row, it did worse: 24 of 43 wrong ones held back | the rule was fixed before the answers; the split by language was not |
| The same wages, given only when Docling's text has the same wage for the same class on that page | 290 given, 12 wrong, 278 of 445 right ones kept. Without Marathi 287, 10 and 277 of 422. Given only when the row's own sums hold: 361, 38 and 323 of 445 | added when the results above were known |
| The same wages, held to the area, the kind of work and the start date as well | Right in everything: 224 of 607 with no check, 112 of 265 when Patram is asked again, 171 of 290 when Docling must agree. Of those 290, 12 have a wrong amount, 33 name one of the three wrongly and 74 leave one out | added after a reviewer asked |
| Pages in the scripts Patram reads worst, cut into three strips: read | Marathi, 423 figures: Patram 149, in strips 302; Docling 364, in strips 390. Kannada, 56 figures: Patram 56 and 56 | one way of cutting, fixed before |
| Real scans in the blind tests, 1,358 figures on 56 pages (56 scans and 28 typed; the 85th page has no figure to find) | Patram 88.0%, Docling 94.3%, Qwen3-VL 68.6%, Tesseract 65.2%. Without Marathi, 1,160 figures: 99.6%, 96.4%, 77.4% and 65.3%. On the 28 typed pages, 698 figures, a Marathi one among them: 83.2%, 96.3%, 85.7% and 76.8% | yes |
| All five blind tests with Qwen3-VL 8B, a general model of about Patram's size | Read 74.4%, placed 15.8%, a wrong wage in 90 of 396 rows. On 12 pages it ran in circles or left the table out, and read no figure there. It got one prompt, spelled out in full, because it was not trained on Patram's | yes |
| Qwen3-VL with its makers' own prompt for whole pages, 1,537 figures on the 72 blind pages it finished before our free GPU time ran out | 58.0% read, against 78.2% with our prompt and 89.5% for Patram. It gave none of the figures on 25 pages, against 10 | the prompt was tried after the others |
| The first three tests by layout | Known layouts, 96 figures: placed 100%, Docling 75.0%. Layouts never seen, 736 figures: 7.3%, Docling 3.0% | yes |
| The same sets with today's rules | placed 99.4%, 98.0%, 100%, 100%, 95.6%, 96.2% of the fourth test's Hindi and English figures and 88.4% of the fifth test's known states, no wrong wage. The fifth test's new states 25.8%, 6 of 37 rows wrong, all Marathi. The fourth's Marathi and Kannada still 0% | no |
| One digit altered on each of 44 scans | 44 caught, 42 on the first run; no false alarms. Docling: 44 caught, though it misread 4 of the 44 figures and 6 more could not be placed | no |
| Patram asked directly, handed the right page, 99 questions | 48 right rates, or 24 when it may decline; Dihadi 99 | no |
| The 52 pages as poor 700 px copies: figures read, placed | Patram 98.1%, 72.2%; Docling 91.0%, 24.6% | no |
| Whole page against the table alone, placed | Patram 94.5% against 76.1% | no |
| Search: 58 Hindi-script questions over 209 pages, right state first | matching words 3, Param 2 Embedding 29, Dihadi 58 | no |
| The same with all 105 questions, right order first | matching words 17, Param 2 Embedding 15, Dihadi 105 | no |
| TAT-DQA, a public set: 1,663 questions, find the right one of 271 report pages | No real difference between readers. Word search put the right page first for 43.2% on Patram's text, 42.9% on Docling's and 42.6% on Tesseract's, in the first five for 69.9%, 69.9% and 69.6% (nDCG@5 57.5, 57.4 and 57.2; the ColPali paper reports 62.7 for word search on this set, perhaps with other pages or word splitting) | public set |
| The same, 500 questions answered by Patram from the picture of the page that was found | 18.8% exactly right, or 35.0% when handed the right page: 51.1% where the answer is copied from the page, 16.1% where it has to be worked out. Patram often gave one answer twice, because our prompt allowed several; counting repeats once, which we added afterwards, gives 21.4% and 40.6% | public set |
| TableVQA-Bench, all 1,500 questions, official scorer | Patram from the picture 70.7% ([2024 paper](https://arxiv.org/abs/2404.19205): GPT-4V 54.5%) | public set |
| The same, first 500, answered by Patram from each reader's text | Patram's reading 64.8%, Docling's 62.2% (gap 2.6, 95% interval +0.4 to +4.8); on the first 100 the gap was 2.0 (−3 to +7), on 200 3.5 (0 to +7), on 300 3.0 (+0.3 to +6). 71.6% straight from the picture | public set |
| TableVQA-Bench, first 100 questions, official scorer | Patram from the picture 63, Patram plus written queries 55, so the queries were dropped | used to decide |
| 147 questions we wrote the way workers ask | 147 right, no invented rates | no |
| 40 questions on the states added later | 40 right | no |
| 390 questions by an outside AI model, three rounds | understood 279, asked 85, misread 26 (rounds: 6 of 150, 5 of 120, 15 of 120) | yes |
| Is the right cell marked? 1,009 figures | 72 of 846 marks were on the wrong row when first checked. Now 913 marked, all right: 675 confirmed by a second program (RapidOCR), 238 by eye. 96 shown without a mark | no |

</details>

The blind scores run the old code from this repository's history, so clone it in full, not with `--depth 1`.

## Ask it something

```bash
python -m dihadi "दिल्ली में हेल्पर हूँ, ₹600 रोज़ मिलते हैं"
```

The page with the cell marked is saved as `marked.png`. The phone page is [live here](https://keshav-kr-agrawal.github.io/Dihadi/). To run it yourself, serve the folder and open http://localhost:8000/web/

```bash
python -m http.server
```

### With your own order

Any PDF, scan or photo of a wage order. This needs Patram itself. Two 16 GB T4 GPUs were enough here.

```bash
pip install -r kaggle/requirements.txt torch transformers==4.57.6 accelerate einops
```

```bash
python -m dihadi "Helper, 600 a day" --file order.pdf
```

To have a second reader check the rate, give Docling an environment of its own. It needs no GPU and took 30 seconds here on a two-page order.

```bash
python -m venv docling && docling/bin/pip install docling==2.159.2 rapidocr==3.10.1 onnxruntime==1.32.0 && export DIHADI_DOCLING=docling/bin/python
```

To use the server from Patram's model card instead, run `bash kaggle/serve.sh` and set `DIHADI_VLLM_URL=http://127.0.0.1:8000`.

## How it works

| Step | What does it | File |
|---|---|---|
| Read the page | Patram 1.5, "Extract all text from this page." Tables come back as HTML | `dihadi/patram.py` |
| Rebuild the table | Code: merged cells, tables that run over the page, headings in English or Hindi | `dihadi/table.py`, `dihadi/hindi.py` |
| Turn rows into rates | Code: worker, area, kind of work, start date, starting rate, allowance, total | `dihadi/rates.py`, `dihadi/whole.py` |
| Unknown layout | When the rules find no rates, Patram lists them itself, and code keeps only the rows the page agrees with | `dihadi/second.py` |
| Ask a second reader | On an order nobody has checked, Docling reads the page too. If it does not find the same wage for the same class of worker, or the order is in Marathi, Dihadi does not vouch for the rate. Without Docling, Patram is asked again about the one figure | `dihadi/agree.py`, `dihadi/second.py` |
| Check them | Code: the page's own sums, then the orders before and after | `dihadi/checks.py` |
| Understand the question | Code: place, work, pay and date, in Hindi, Hinglish, English, Bengali, Punjabi, Odia or Assamese | `dihadi/ask.py`, `dihadi/languages.py` |
| Answer and mark the cell | Code: finds the ruled lines on the scan and draws around the cell | `dihadi/answer.py`, `dihadi/locate.py` |

Patram does all the reading. The arithmetic is done by code, because a sum either adds up or it doesn't.

## Run the reading again

`kaggle/dihadi.ipynb` reads everything from scratch on Kaggle's free pair of T4 GPUs. Each answer is stored with the exact model revision, prompt and picture it belongs to, so a replay cannot use a reading of anything else.

## Data

- `data/orders/`: public government orders, with the source and SHA-256 of each. `served.json` lists the 16 later orders Dihadi also answers from; the tests on 41 orders do not use them. `places.json` lists the orders that have ended, the work each one leaves out, and which area of its state's order a town is in. Most of the newest came from HR and news sites that repost them, because the state sites could not be reached.
- `data/labels/`: every rate, read by eye from the page pictures by the AI assistant that helped build this. A second AI model labelled 14 random pages again from the pictures alone (`second.json`): 134 of 142 wages were the same, and the other 8 differ only in rounding. No person has checked them all. `unseen.json` was committed before any reader saw those pages.
- `data/altered/`: 44 Delhi pages with one digit changed, made by `build.py`.
- `eval/third_party/`: the TableVQA-Bench scorer, with its licence.

The report pages of the page-finding test come from [TAT-DQA](https://github.com/NExTplusplus/TAT-DQA) (CC BY 4.0) and are downloaded only when a model reads them.

Nothing was used to train a model.

## Licence

The code is under the [MIT licence](LICENSE). These parts are not ours and keep their own terms: the government orders and their page pictures, the TAT-DQA questions in `data/questions/tatdqa.json` (CC BY 4.0), the TableVQA-Bench scorer (`eval/third_party/LICENSE.tablevqabench`) and the Anek fonts (`web/fonts/OFL.txt`).
