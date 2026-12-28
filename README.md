# Dihadi

**A worker asks in Hindi whether their daily wage is below the government's rate. Dihadi finds the order, reads the rate off the scanned page, and marks the exact printed cell.**

> दिल्ली में मज़दूर हूँ, ₹600 रोज़ मिलते हैं
>
> **₹110 रोज़ कम मिल रहे हैं.** दिल्ली के आदेश में अकुशल काम की दर ₹710 रोज़ है, 1 अप्रैल 2025 से.

**[Try it on your phone](https://keshav-kr-agrawal.github.io/Dihadi/)** · **[Watch the film](docs/dihadi.mp4)** (2 min 49 s) · **[See the slides](docs/Dihadi-deck.pdf)** · **[Read the two-page write-up](docs/writeup.pdf)**

![The phone page: speak, or choose three things, and get the answer with the printed cell enlarged](docs/phone.png)

## What we found

**Patram reads the figures. The danger is giving one to the wrong worker, and a second, different reader catches most of that.**

We ran five blind tests, on orders our code had never seen. Patram read 86.4% of the 2,056 figures, or 99.7% without four Marathi pages. But of the wages our code then gave to workers, one in four was the wrong amount. So we let it give a wage only when a second reader, Docling, puts the same wage beside the same class of worker:

| Of the 607 wages the frozen code gave | Given | Wrong amount | Right amounts kept | Right in everything |
|---|---|---|---|---|
| No check | 607 | 162 (26.7%) | 445 of 445 | 224 |
| Patram asked again: "whose wage is this?" | 265 | 42 (15.8%) | 223 of 445 | 112 |
| **Docling must agree** | 290 | **12 (4.1%)** | 278 of 445 | 171 |

What this does not show:

- **A right amount is not yet a right answer.** "Right in everything" also asks for the area, the kind of work and the start date: 171 of the 290 (59%). Dihadi also refuses when one description has two wages; of the 187 it then gives, 142 are right in everything (76%). So it always shows the page, and asks the worker to look.
- **One Marathi order gave 84 of the 162 wrong wages.** Without Marathi, 15.6% were wrong with no check, 4.0% when Patram was asked again and 3.5% with Docling. Either guard helps there, and we cannot say which is better.
- **We tried the Docling rule after seeing the results of the other one.** It has nothing to tune, but it still needs a blind test of its own.
- **A new layout still fails.** On new issues of orders from states the code knew, 60.8% of the figures were placed right and none of 115 rows had a wrong wage. On states and kinds of order it had never seen, 2.0%. A layout has to be learned once.

### Patram against other readers

| | Patram 1.5 | Docling | Qwen3-VL 8B | Tesseract |
|---|---|---|---|---|
| Five blind tests, 2,056 figures: read | 86.4% | 94.9% | 74.4% | 69.2% |
| The same without the four Marathi pages, 1,633 figures: read | 99.7% | 97.2% | 83.7% | |
| The same 2,056 figures: placed right | 24.1% | 17.0% | 15.8% | no tables |
| Rows given a wrong wage in those tests | 162 of 609 (26.6%) | 90 of 443 (20.3%) | 90 of 396 (22.7%) | |
| One digit altered on each of 44 scans: caught by the page's own sums | 44 | 44 | | |
| Poor 700 px copies of 52 known pages: figures read | 98.1% | 91.0% | 60.7% | 8.8% |
| Public TableVQA-Bench, first 500: right answers from each reader's text | 64.8% | 62.2% | | |

"Read" does not depend on our code. "Placed right" means the right worker, area, date and column; the code was written on Patram's text, which helps Patram there. Three things to take from it:

- **Patram wins on scans and poor copies.** On the 54 scanned blind-test pages that are not in Marathi, it read 99.6% of 1,160 figures, Docling 96.4%.
- **Patram loses on Marathi.** It read 149 of 423 figures, Docling 364, often taking १ for ९. So Dihadi vouches for no rate on a new Marathi order.
- **You can see this on Patram's own playground.** On 28 December 2026 we gave BharatGen's [playground](https://playground.bharatgen.com/vision/chat) (it needs a login) [page 2 of Delhi's October 2024 order](data/pages/delhi_2024-10_p2.jpg) and asked: "Extract all text from this page." It returned the same table as our saved output, with ₹21,927 for "Matriculate but not Graduate", as printed. The page's own sum, 21,813 + 104, gives ₹21,917. Patram reads what is printed; Dihadi checks whether it adds up. This is one page, tried once by hand.
- **Reading first is not always best.** On clean public tables, Patram answered 71.6% straight from the picture and 64.8% from its own reading. Dihadi reads first because only then can code check the sums, compare orders and mark the cell.

[Every test, with its limits](docs/results.md), is on a page of its own, and the [two-page write-up](docs/writeup.pdf) has the short version.

## What the page does

It works in Hindi, English, Bengali, Punjabi, Odia and Assamese, and answers from 57 orders already read, for 21 states and territories and the Centre, so it needs no GPU. It is made for a small, cheap phone: ask by speaking or by choosing three things, hear the answer read out, send it on WhatsApp. After the first visit it works without a connection, and pages already seen stay readable.

It asks instead of guessing: about pay by the hour, week or half day, about railway or mine work, which has rates of its own, and about the place when a state has several rates. When an order has ended and Dihadi does not have the newer one (Bihar, Chhattisgarh and Chandigarh today), it never says the pay is enough, and names the end date. When part of the pay is handed back, or one amount is for several people, it asks what one person keeps, and when money is cut it does not say the pay is enough. MGNREGA work, which has a wage of its own, gets no rate. Work that an order leaves out or gives a rate of its own, like brick kilns in Haryana or farm work in Punjab, gets no rate, only the page to look at. When an order is more than 200 days old, the page calls it the old order and says a newer rate may be out.

Minimum wage orders are mostly scans, mostly in English, and many states revise them twice a year. (Of the 136 labelled pages with figures, 103 are scans and 33 were typed. Every reader gets the picture, never the text inside a PDF.) All nine Delhi orders first collected, from 2020 to 2025, warn that a "case of tampering with the order has come to our notice". So Dihadi does two jobs: it reads the rate, and it checks the page before trusting it.

- **Reads** each order page with [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B).
- **Checks** the figures against the page's own sums (old rate + allowance = new rate, month ÷ 26 = day) and against the orders before and after it. A figure that fails is not vouched for.
- **Says so** when it has no order for a place or a date. It never guesses a rate, and it says "below the rate on this order", not "illegal".

In Hindi, Hinglish and English, an AI model that had not seen the code wrote 390 questions. Run once on frozen code, Dihadi understood 279, asked for a missing detail in 85 and misread 26. In 400 harder ones on purpose, such as pay by the piece, money handed back or wages owed, the first answer was wrong or falsely comforting in 52 (13%), and three rounds of fixes did not lower that on new questions. So "not below the rate" now always says what it depends on. We corrected the rules after each round ([details](docs/results.md#how-well-it-understands-questions)). The text in Bengali, Punjabi, Odia and Assamese was checked by an AI model, not yet by native speakers.

Every page in the film is a real order or one of our altered test copies, and every frame is drawn by the code in `docs/video/`. In the part on how it works, the model, the command and the live site are real runs: Patram read that page on a computer without a GPU, and the film only speeds it up ([its output, second by second](docs/video/patram_run.jsonl)). The photos in the slides are AI-generated illustrations. The voices, sounds and music are synthetic, made with ElevenLabs.

## See the results

No GPU is needed. Every reading by the models is recorded in `recordings/`, and one command replays them and prints every table in two to four minutes. The first run also downloads the public benchmark, about 140 MB.

```bash
pip install -r requirements.txt
```

```bash
python evaluate.py
```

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
