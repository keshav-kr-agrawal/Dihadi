# Dihadi

**A worker asks in Hindi whether their daily wage is below the government's rate. Dihadi finds the order, reads the rate off the scanned page, and marks the exact printed cell.**

> दिल्ली में मज़दूर हूँ, ₹600 रोज़ मिलते हैं
>
> **₹110 रोज़ कम मिल रहे हैं.** दिल्ली के आदेश में अकुशल काम की दर ₹710 रोज़ है, 1 अप्रैल 2025 से.

![The answer on a phone, with the printed cell marked](docs/phone.png)

Minimum wage orders are scans, mostly in English, and many states revise them twice a year. All nine Delhi orders here, from 2020 to 2025, warn that a "case of tampering with the order has come to our notice". So Dihadi does two jobs: it reads the rate, and it checks the page before trusting it.

- **Reads** each order page with [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B).
- **Checks** the figures against the page's own sums (old rate + allowance = new rate, month ÷ 26 = day) and against the orders before and after it. A figure that fails is not vouched for.
- **Says so** when it has no order for a place or a date. It never guesses a rate, and it says "below the rate on this order", not "illegal".

## See the results

No GPU is needed. Every reading by the models is recorded in `recordings/`, and one command replays them and prints every table.

```bash
pip install -r requirements.txt
```

```bash
python evaluate.py
```

The summary table goes here once the last readings are in.

## Ask it something

```bash
python -m dihadi "दिल्ली में हेल्पर हूँ, ₹600 रोज़ मिलते हैं"
```

The page with the cell marked is saved as `marked.png`. To use the phone page, serve the folder and open http://localhost:8000/web/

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
| Check them | Code: the page's own sums, then the orders before and after | `dihadi/checks.py` |
| Understand the question | Code: place, work, pay and date, from Hindi, Hinglish or English | `dihadi/ask.py` |
| Answer and mark the cell | Code: finds the ruled lines on the scan and draws around the cell | `dihadi/answer.py`, `dihadi/locate.py` |

Patram does all the reading. The arithmetic is done by code, because a sum either adds up or it doesn't.

## Run the reading again

`kaggle/dihadi.ipynb` reads everything from scratch on Kaggle's free pair of T4 GPUs. Each answer is stored with the exact model revision, prompt and picture it belongs to, so a replay cannot use a reading of anything else.

## Data

- `data/orders/`: public government orders, with the source and SHA-256 of each. Most of the newest came from HR and news sites that repost them, because the state sites could not be reached.
- `data/labels/`: every rate, read by eye from the page pictures. `unseen.json` was committed before any reader saw those pages.
- `data/altered/`: 44 Delhi pages with one digit changed, made by `build.py`.
- `eval/third_party/`: the TableVQA-Bench scorer, with its licence.

Nothing was used to train a model.
