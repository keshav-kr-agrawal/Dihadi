# Dihadi

**A worker asks in Hindi whether their daily wage is below the government's rate. Dihadi finds the order, reads the rate off the scanned page, and marks the exact printed cell.**

> दिल्ली में मज़दूर हूँ, ₹600 रोज़ मिलते हैं
>
> **₹110 रोज़ कम मिल रहे हैं.** दिल्ली के आदेश में अकुशल काम की दर ₹710 रोज़ है, 1 अप्रैल 2025 से.

**[Try it on your phone](https://keshav-kr-agrawal.github.io/Dihadi/)** in Hindi, English, Bengali, Punjabi, Odia or Assamese. It answers from 57 orders already read, for 21 states and territories and the Centre, so it needs no GPU. It is made for a small, cheap phone: ask by speaking or by choosing three things, hear the answer read out, send it on WhatsApp. After the first visit it works without a connection, and pages already seen stay readable.

It asks instead of guessing: about pay by the hour, week or half day, about railway or mine work, which has rates of its own, and about the place when a state has several rates. When an order has ended and Dihadi does not have the newer one (Bihar, Chhattisgarh and Chandigarh today), it never says the pay is enough, and names the end date. Work that an order leaves out or gives a rate of its own, like brick kilns in Haryana or farm work in Punjab, gets no rate, only the page to look at.

In Hindi, Hinglish and English, an AI model that had not seen the code wrote 270 questions in two rounds. Run once on frozen code, Dihadi understood 196, asked for a missing detail in 65 and misread 9. The rules were then corrected on them: 267, 3 and 0.

The four newer languages were tested with questions written, by another AI model, without sight of the word lists. In the first 100, the page understood 78, asked for a missing detail in 17 and misread 5. After fixes, in 80 new ones it understood 50, asked in 29 and misread 1. All 180 are now in `tests/test_languages.py`. The text in these languages was checked by an AI model, not yet by native speakers, and a phone may lack a voice for Odia or Assamese; then the page hides the Listen button.

**[Watch the film](docs/dihadi.mp4)** (1 min 50 s). Every page in it is a real order or one of our altered test copies, and every frame is drawn by the code in `docs/video/`. The voices, sounds and music are synthetic, made with ElevenLabs.

![The phone page: speak, or choose three things, and get the answer with the printed cell enlarged](docs/phone.png)

Minimum wage orders are scans, mostly in English, and many states revise them twice a year. All nine Delhi orders first collected, from 2020 to 2025, warn that a "case of tampering with the order has come to our notice". So Dihadi does two jobs: it reads the rate, and it checks the page before trusting it.

- **Reads** each order page with [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B).
- **Checks** the figures against the page's own sums (old rate + allowance = new rate, month ÷ 26 = day) and against the orders before and after it. A figure that fails is not vouched for.
- **Says so** when it has no order for a place or a date. It never guesses a rate, and it says "below the rate on this order", not "illegal".

## What we found

**Patram read all 2,366 figures we labelled on 112 scanned pages, but only 41 of the 198 on two pages in Marathi. What fails next is putting each figure beside the right worker: in four blind tests that worked for one figure in five. Asked a second time about each wage our code gave there, Patram held back 69 of the 78 wrong ones, and 128 of the 299 right ones. And reading well does not reveal a changed figure. The page's own sums do, when it prints them: they caught one altered digit on all 44 Delhi scans.**

| | Patram 1.5 | Docling | Qwen3-VL 8B | Tesseract |
|---|---|---|---|---|
| Four blind tests, 1,405 figures on 62 pages: read | 88.8% | 94.7% | 76.7% | 76.7% |
| The same without the two Marathi pages, 1,207 figures: read | 100% | 96.8% | 86.4% | |
| The same 1,405 figures: placed right | 19.6% | 12.5% | 15.2% | no tables |
| Rows given a wrong wage in those tests | 78 of 378 | 62 of 286 | 41 of 268 | |
| Wrong among the wages given, before and after Patram's second look | 20.7%, then 5.0% | | | |
| One digit altered on each of 44 scans: caught by the page's own sums | 44 | 44 | | |
| Poor 700 px copies of 52 known pages: figures read | 98.1% | 91.0% | | 8.8% |
| Public TableVQA-Bench, first 500: right answers from each reader's text | 64.8% | 62.2% | | |

"Placed right" means the right worker, area, date and column. The code was written on Patram's text, which helps Patram there; "read" does not depend on our code. On one Marathi page Patram repeated empty cells until it ran out of room, and on the other it misread clear Devanagari digits. A new layout needs a person to look at the marked cell, and Dihadi says so. The two-page [write-up](docs/writeup.pdf) has the rest, including what went wrong.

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
| Patram asked a second time about each of the 377 wages the frozen code gave in the blind tests: whose is it, and is it the whole wage? | Held back 69 of 78 wrong wages, and also 128 of 299 right ones. Of the 180 left, 9 are wrong. Shown only the heading and the row, it did worse: 24 of 43 wrong ones held back | the rule was fixed before the answers |
| Marathi and Kannada pages cut into three strips, 254 figures: read | Patram 38.2%, in strips 69.7% (Marathi 41, then 121 of 198). Docling 78.0%, in strips 82.3% | one way of cutting, fixed before |
| All four blind tests with Qwen3-VL 8B, a general model of about Patram's size | Read 76.7%, placed 15.2%, a wrong wage in 41 of 268 rows. On six pages it ran in circles until it was out of room, and on three it left the table out; the other 53 it read well, except one in Marathi. It got one prompt, spelled out in full, because it was not trained on Patram's | yes |
| The first three tests by layout | Known layouts, 96 figures: placed 100%, Docling 75.0%. Layouts never seen, 736 figures: 7.3%, Docling 3.0% | yes |
| The same sets with today's rules | placed 99.4%, 98.0%, 100%, 100%, 95.6%, and 96.2% of the fourth test's Hindi and English figures, no wrong wage. Marathi and Kannada still 0% | no |
| One digit altered on each of 44 scans | 44 caught, 42 on the first run; no false alarms. Docling: 44 caught, though it misread 7 of the 44 figures | no |
| Patram asked directly, handed the right page, 101 questions | 49 right rates, or 25 when it may decline; Dihadi 101 | no |
| The 52 pages as poor 700 px copies: figures read, placed | Patram 98.1%, 72.2%; Docling 91.0%, 25.9% | no |
| Whole page against the table alone, placed | Patram 94.5% against 76.1% | no |
| Search: 59 Hindi-script questions over 209 pages, right state first | matching words 3, Param 2 Embedding 30, Dihadi 59 | no |
| The same with all 107 questions, right order first | matching words 17, Param 2 Embedding 17, Dihadi 107 | no |
| TAT-DQA, a public set: 1,663 questions, find the right one of 271 report pages | No real difference between readers. Word search put the right page first for 43.2% on Patram's text, 42.9% on Docling's and 42.6% on Tesseract's, in the first five for 69.9%, 69.9% and 69.6% (nDCG@5 57.5, 57.4 and 57.2) | public set |
| The same, 500 questions answered by Patram from the picture of the page that was found | 18.8% exactly right, or 35.0% when handed the right page: 51.1% where the answer is copied from the page, 16.1% where it has to be worked out. Patram often gave one answer twice, because our prompt allowed several; counting repeats once, which we added afterwards, gives 21.4% and 40.6% | public set |
| TableVQA-Bench, all 1,500 questions, official scorer | Patram from the picture 70.7% ([2024 paper](https://arxiv.org/abs/2404.19205): GPT-4V 54.5%) | public set |
| The same, first 500, answered by Patram from each reader's text | Patram's reading 64.8%, Docling's 62.2% (gap 2.6, 95% interval +0.4 to +4.8); on the first 100 the gap was 2.0 (−3 to +7), on 200 3.5 (0 to +7), on 300 3.0 (+0.3 to +6). 71.6% straight from the picture | public set |
| TableVQA-Bench, first 100 questions, official scorer | Patram from the picture 63, Patram plus written queries 55, so the queries were dropped | used to decide |
| 147 questions we wrote the way workers ask | 147 right, no invented rates | no |
| 40 questions on the states added later | 40 right | no |
| 270 questions by an outside AI model | understood 196, asked 65, misread 9 | yes |
| Is the right cell marked? 1,003 figures | 72 of 846 marks were on the wrong row when first checked. Now 913 marked, all right: 675 confirmed by a second program (RapidOCR), 238 by eye. 90 shown without a mark | no |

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

To use the server from Patram's model card instead, run `bash kaggle/serve.sh` and set `DIHADI_VLLM_URL=http://127.0.0.1:8000`.

## How it works

| Step | What does it | File |
|---|---|---|
| Read the page | Patram 1.5, "Extract all text from this page." Tables come back as HTML | `dihadi/patram.py` |
| Rebuild the table | Code: merged cells, tables that run over the page, headings in English or Hindi | `dihadi/table.py`, `dihadi/hindi.py` |
| Turn rows into rates | Code: worker, area, kind of work, start date, starting rate, allowance, total | `dihadi/rates.py`, `dihadi/whole.py` |
| Unknown layout | When the rules find no rates, Patram lists them itself, and code keeps only the rows the page agrees with | `dihadi/second.py` |
| Look twice | On an order nobody has checked, Patram is asked again about the one figure, without being told what the code said. If it answers otherwise, no rate is given | `dihadi/second.py` |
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
