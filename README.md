![docdefer: an invoice with four accepted values and one passed to a person](docs/cover.png)

# docdefer

[![Tests](https://github.com/hei1sme/docdefer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/hei1sme/docdefer/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-214CE8)
[![Code license: MIT](https://img.shields.io/badge/code-MIT-214CE8)](LICENSE)

**A model reads your invoice. Which of its answers can you trust without looking?**

docdefer reads Vietnamese invoices on your own computer. It links each of eight values to its place on the page, accepts the
ones that other evidence supports, and passes the rest to a person with the reason.

<!-- headline -->
**On five layout families it had never seen, docdefer accepted 73.9% of the fields by itself, and 1.9% of those were wrong** (24 of 1242, 95% interval 1.0 to 3.0). Accepting every answer of the same model would give 23.7% wrong. The target of 2% was met, but only just: the interval reaches above it.
<!-- /headline -->

![Error against share accepted](docs/curve.svg)

<!-- methods -->
| Method | Fields accepted | Error among accepted | 95% interval | Wrong |
|---|---:|---:|---:|---:|
| OCR and rules, accept everything found | 76.3% | 17.7% | 11.3 to 24.5 | 227 of 1282 |
| OCR and rules, threshold on OCR confidence | 0% | – | – | accepts nothing |
| Vision model, accept everything found | 99.3% | 23.7% | 20.8 to 27.1 | 396 of 1668 |
| Vision model, threshold on its own probability | 0% | – | – | accepts nothing |
| **docdefer** | 73.9% | 1.9% | 1.0 to 3.0 | 24 of 1242 |
| docdefer, plain threshold (2.5% coverage steps) | 73.9% | 1.9% | 1.0 to 3.0 | 24 of 1242 |
| docdefer, plain threshold (all calibration cutoffs) | 74.6% | 2.6% | 1.4 to 3.8 | 32 of 1254 |
<!-- /methods -->

The dashes mean that no threshold passed the 2% rule on the calibration pages, so the method accepts nothing. Why the
model's own confidence is not enough:

<!-- sure -->
Of 1079 values that the model gave with a probability of at least 99%, 80 were wrong or contradicted (7.4%). It was sure about the characters, not about the field.
<!-- /sure -->

One caution about the comparison:

<!-- precisetext -->
The stored probabilities are rounded, which ties many fields at 100% and hurts this baseline. On 126 development pages we asked again and kept every digit. The surest 153 of 990 values then had 1.3% errors instead of 4.9% among the 552 tied ones, but the surest 270 already had 3.7%. So exact probabilities might let this baseline accept a small share of the fields, not nothing.
<!-- /precisetext -->

All pages are synthetic. **Synthetic pages are easier than real ones**: no handwriting, stamps, folds or odd scans.
Expect worse numbers on your invoices. Details, all tables and every accepted error: **[technical report](docs/REPORT.md)**.

## See it in two minutes, without a GPU

Python 3.11 or later. Tested on Linux with Python 3.12.

```bash
git clone https://github.com/hei1sme/docdefer.git && cd docdefer
python -m venv .venv && source .venv/bin/activate
pip install -e .
docdefer demo
```

Open http://127.0.0.1:8430. The demo shows eight test pages with **saved** model answers; no model runs. Green fields were
accepted, orange fields wait for you. Select a field to see its place on the page, confirm or correct it, and
download the log. The page speaks Vietnamese and English.

One value on the last page was accepted and is wrong. Can you find it?

![The review page](docs/review.png)

## Read your own invoices

You need a GPU with about 4.5 GB of free memory, or patience on a CPU (not tested).

```bash
docdefer setup                       # downloads the model and the OCR data, about 3 GB, and checks their hashes
```

`setup` does not download the llama.cpp server. Take a build for your system from
[its releases](https://github.com/ggml-org/llama.cpp/releases) (tested: b13815, CUDA 13) and unpack it into
`~/.cache/docdefer/llama`, or set `DOCDEFER_LLAMA_SERVER` to the `llama-server` file. Then:

```bash
docdefer read invoice.jpg            # prints the eight fields, the decision and the reason
docdefer serve                       # the same page as the demo, with a button to read new images
```

Images stay on your computer. The page only listens on 127.0.0.1. Corrections go to `reviews/corrections.jsonl`, one line
for each decision of a person.

## How it decides

1. Qwen3-VL-4B copies the value and gives a box, or says that the field is missing.
2. Tesseract reads the page as a second reader. If it finds the same text, its tighter box is used.
3. Some findings always go to a person: nothing found, an illegal format, amounts that do not add up, an amount in words
   that differs, two different invoice numbers.
4. The rest gets a small logistic score from the model's probability, the OCR, simple label rules and the sum. One
   threshold, chosen on other layouts, decides.

Fields: seller, seller tax code, invoice number, date, buyer, amount before VAT, VAT, total.

## How it was tested

504 pages, 12 hand-written layout families, 36 templates. Whole families were kept apart: 3 for development, 4 to choose the
threshold, 5 for the final test. Some pages are blurred, tilted, shaded or faded; some lack a field; some contradict
themselves, and accepting a contradicted field always counts as an error. The rules were
[written down](docs/PROTOCOL.md) before the first result.

**There is no guarantee for a new layout.** The threshold rule is careful with statistics, but its promise needs new
invoices that come from the same source as the calibration pages. Yours do not.

## What did not work

<!-- failed -->
- **Missing fields.** 11 of the 24 accepted errors are on pages where a field is missing. The model then takes a neighbour, such as a waybill or contract number. OCR reads the same number and agrees, because the number is really there.
- **The model's own probability.** On the calibration pages even the strictest step accepted 676 fields with 37 errors (5.5%), so no threshold on it reached 2%.
- **Names.** The model copied only 35.2% of the names exactly. 231 of 269 wrong names differ only in Vietnamese marks. docdefer sends 70.5% of the names to a person.
- **Amounts in words.** 4 of 9 pages where the words and the figures differ were not noticed, because OCR could not read the words well enough.
- **A 1% target.** The threshold for 1% gave 1.6% on the new families.
- **Two invoice numbers.** On the calibration pages 42 of 50 such alarms were false. They cost time, not correctness.
- **Labels copied with the value.** 58 of 60 illegal values were a label and the value together, such as "MST: 0312…". They go to a person although the digits may be right.
<!-- /failed -->

And on real photos:

<!-- cordtext -->
The set has 100 real photos of Indonesian receipts. After leaving out 11 labels, we scored 289 amount slots on 99 photos. With nothing changed, docdefer accepted 22.8% of the scored slots and 13.6% of those were wrong (9 of 66). In all of these errors the receipt has no such field and the tool returned another amount, usually the total as the amount before tax; no accepted value was wrong when the field exists. The model also returned nothing for 115 of 192 labelled amounts. **The threshold does not travel to another country and a real camera.**
<!-- /cordtext -->

## Limits

- Eight header fields of one-page invoices in Vietnamese. No line items, no PDF input, no handwriting.
- The same person wrote the layouts, the rules and the prompt.
- Four calibration families and five test families are few. The intervals above say how much that matters.
- The tool copies what is printed. It does not check a tax code against any register.
- This is not accounting advice, and a person stays responsible for what is booked.

## Next steps, not built

Questions over a folder of invoices with answers that point to the page, an MCP server, line items, PDF input, and a test
on real invoices whose owners agree.

## Run the tests and the evaluation

```bash
pip install -e ".[bench,dev]"
pytest
PYTHONPATH=. python bench/tables.py --check    # every table must match the saved result files
```

To repeat everything from the pages on, see [bench/README.md](bench/README.md).

## Credits

- The accept-or-defer method and its traps: [arXiv 2608.14639](https://arxiv.org/abs/2608.14639).
- [Qwen3-VL](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF) (Apache-2.0), [llama.cpp](https://github.com/ggml-org/llama.cpp)
  (MIT), [Tesseract](https://github.com/tesseract-ocr/tesseract) (Apache-2.0) through
  [tesserocr](https://github.com/sirfz/tesserocr) (MIT).
- [CORD-v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) (CC BY 4.0) by NAVER Clova, used as a public reference point.
- Other open Vietnamese work. The closest we found is [ViDocLens](https://github.com/minhnguyen1210/ViDocLens): small models for
  receipts, checked with OCR, that can abstain or ask a larger model.
  [VN-InvoiceParser](https://github.com/lequoccuong141/VN-InvoiceParser) marks invoice fields to check when the sum or a format is
  wrong, and [ai-expense-automation-vn-sme](https://github.com/Lehuyhoang1710/ai-expense-automation-vn-sme) sends receipts whose
  sums fail to a larger model. See also [MC-OCR](https://github.com/manhph2211/MC-OCR),
  [vietnamese-ocr](https://github.com/bmd1905/vietnamese-ocr) and [einvoice-lens](https://github.com/thuyetbao/einvoice-lens). Our
  angle is an invoice tool with a measured error among accepted fields on layout families that were kept apart. We did
  not compare docdefer with these projects.

Built by [Le Nguyen Gia Hung](https://heiisme.me) with help from Claude Code. MIT licence.
