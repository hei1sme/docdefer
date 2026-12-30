# docdefer

**A model reads your invoice. Which of its answers can you trust without looking?**

docdefer reads Vietnamese invoices on your own computer. It links each of eight values to its place on the page, accepts the
ones that other evidence supports, and passes the rest to a person with the reason.

@@HEADLINE@@

![Error against share accepted](docs/curve.svg)

<!-- methods -->
<!-- /methods -->

@@READING@@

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

Open http://127.0.0.1:8430. The demo shows @@NDEMO@@ test pages with **saved** model answers; no model runs. Green fields were
accepted, orange fields wait for you. Select a field to see its place on the page, confirm or correct it, and
download the log. The page speaks Vietnamese and English.

![The review page](docs/review.png)

## Read your own invoices

You need a GPU with about @@VRAM@@ GB of free memory, or patience on a CPU (not tested).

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

@@FAILED@@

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

Built by Le Nguyen Gia Hung with help from Claude Code. MIT licence.
