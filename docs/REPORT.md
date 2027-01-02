# docdefer: technical report

Version 0.1, December 2026. The questions, splits, measures and the threshold rule were fixed in
[PROTOCOL.md](PROTOCOL.md) and committed before any page was read. Every table below is written by
`bench/tables.py` from the files in `results/`.

## 1. Question

A vision model reads an invoice and gives eight values. Some are wrong, and the wrong ones look as sure as the right
ones. On layouts the system has never seen, how many fields can it accept by itself while the error among accepted
fields stays below 2%?

The accept-or-defer method is not new. *Valid Per-Field Selective Risk Control for Document Extraction*
([arXiv 2608.14639](https://arxiv.org/abs/2608.14639)) studies it with guarantees and shows how it fails when fields of one
document are treated as independent, or when the score and the threshold are fitted on the same data. We took both
lessons. What we add is a small tool for Vietnamese invoices that runs on a laptop, and a measurement on layout
families that were kept apart.

## 2. Data

504 synthetic pages from 12 hand-written layout families with 3 templates each. The families were drawn at random into
development (3), calibration (4) and test (5). Each value carries a marker in the HTML, so the browser tells its true
place, and tilting the page moves the true box too. 40% of the pages are clean; the others are blurred, tilted, shaded,
faded or a mix. 15% of the pages lack one or two fields and 15% contradict themselves.

A field that a contradiction touches has no right value. **Accepting it always counts as an error**, also when the text
was copied perfectly.

All names are invented and playful, tax codes fail the official check digit on purpose, and every page says that it is
simulated.

## 3. Method

1. **The model.** Qwen3-VL gets the page and one prompt. A grammar forces one line of JSON with a text and a box for each
   field, or null. We keep the probability of every token.
2. **The second reader.** Tesseract reads the page after two steps: dividing by the local paper colour, which removes
   shadows, and turning the page until the text rows are level.
3. **The witnesses.** For each value: does OCR read the same text somewhere, and inside the model's box? Do simple label
   rules find the same value? Do the amounts add up? Does the amount in words agree?
4. **The place.** When OCR finds the text (similarity at least 0.8), its box is shown, else the box of the model.
5. **The decision.** Nothing found, an illegal format or a contradiction always goes to a person. The rest gets a logistic
   score with nine inputs, fitted on development pages. One threshold, chosen on calibration pages, decides.

The threshold rule starts strict and becomes looser in steps. It stops as soon as an upper bound for the error is above
the target. One bound looks at fields, the other at whole templates, because the errors of one template come together.

## 4. Results on the five test families

<!-- headline -->
**On five layout families it had never seen, docdefer accepted 73.9% of the fields by itself, and 1.9% of those were wrong** (24 of 1242, 95% interval 1.0 to 3.0). Accepting every answer of the same model would give 23.7% wrong. The target of 2% was met, but only just: the interval reaches above it.
<!-- /headline -->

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

![Error against share accepted](curve.svg)

<!-- sure -->
Of 1079 values that the model gave with a probability of at least 99%, 80 were wrong or contradicted (7.4%). It was sure about the characters, not about the field.
<!-- /sure -->

### Other targets

"Careful" is the rule of the protocol. "Plain" takes the largest share with a calibration error at or below the target
on the grid of 2.5% coverage steps.

<!-- targets -->
| Target and rule | Fields accepted | Error among accepted | 95% interval | Wrong |
|---|---:|---:|---:|---:|
| 1%, careful | 71.8% | 1.6% | 0.7 to 2.7 | 19 of 1206 |
| 1%, plain | 73.9% | 1.9% | 1.0 to 3.0 | 24 of 1242 |
| 2%, careful | 73.9% | 1.9% | 1.0 to 3.0 | 24 of 1242 |
| 2%, plain | 73.9% | 1.9% | 1.0 to 3.0 | 24 of 1242 |
| 5%, careful | 73.9% | 1.9% | 1.0 to 3.0 | 24 of 1242 |
| 5%, plain | 76.1% | 3.8% | 2.4 to 5.3 | 49 of 1278 |
<!-- /targets -->

### By layout family, image, content and field

<!-- family -->
| Test family | Fields | Error, accept everything | docdefer accepts | Error among accepted | Wrong |
|---|---:|---:|---:|---:|---:|
| landscape | 336 | 17.9% | 80.1% | 1.1% | 3 of 269 |
| side_panel | 336 | 26.0% | 72.3% | 2.1% | 5 of 243 |
| transport | 336 | 23.3% | 71.7% | 3.3% | 8 of 241 |
| utility | 336 | 29.6% | 68.8% | 1.7% | 4 of 231 |
| vat_classic | 336 | 21.9% | 76.8% | 1.6% | 4 of 258 |
<!-- /family -->

<!-- quality -->
| Image | Fields | Error, accept everything | docdefer accepts | Error among accepted | Wrong |
|---|---:|---:|---:|---:|---:|
| blur | 168 | 31.0% | 67.3% | 4.4% | 5 of 113 |
| clean | 752 | 22.6% | 75.4% | 1.4% | 8 of 567 |
| contrast | 224 | 20.3% | 77.2% | 1.2% | 2 of 173 |
| mix | 112 | 24.1% | 71.4% | 5.0% | 4 of 80 |
| shadow | 264 | 23.5% | 74.6% | 0.5% | 1 of 197 |
| tilt | 160 | 26.4% | 70.0% | 3.6% | 4 of 112 |
<!-- /quality -->

<!-- kind -->
| Page content | Fields | Error, accept everything | docdefer accepts | Error among accepted | Wrong |
|---|---:|---:|---:|---:|---:|
| missing | 176 | 25.6% | 69.3% | 9.0% | 11 of 122 |
| normal | 1312 | 20.8% | 76.8% | 0.8% | 8 of 1008 |
| sum | 64 | 56.2% | 39.1% | 0.0% | 0 of 25 |
| twice | 56 | 33.9% | 64.3% | 0.0% | 0 of 36 |
| words | 72 | 36.1% | 70.8% | 9.8% | 5 of 51 |
<!-- /kind -->

<!-- field -->
| Field | Fields | Error, accept everything | docdefer accepts | Error among accepted | Wrong |
|---|---:|---:|---:|---:|---:|
| buyer_name | 210 | 69.4% | 27.1% | 8.8% | 5 of 57 |
| invoice_date | 210 | 1.0% | 98.6% | 0.0% | 0 of 207 |
| invoice_no | 210 | 20.8% | 81.4% | 4.7% | 8 of 171 |
| seller_name | 210 | 60.5% | 31.9% | 3.0% | 2 of 67 |
| seller_tax_id | 210 | 15.5% | 80.0% | 0.0% | 0 of 168 |
| subtotal | 210 | 7.6% | 92.4% | 1.0% | 2 of 194 |
| total | 210 | 8.6% | 89.5% | 2.7% | 5 of 188 |
| vat_amount | 210 | 6.3% | 90.5% | 1.1% | 2 of 190 |
<!-- /field -->

### Exact match when everything is accepted

A missing field counts as right when nothing is returned. A contradicted field is never right.

<!-- exact -->
| Field | OCR and rules | Vision model |
|---|---:|---:|
| `seller_name` | 43.8% | 39.5% |
| `seller_tax_id` | 80.5% | 84.8% |
| `invoice_no` | 76.2% | 79.5% |
| `invoice_date` | 73.8% | 99.0% |
| `buyer_name` | 63.3% | 31.0% |
| `subtotal` | 75.2% | 92.4% |
| `vat_amount` | 63.8% | 93.8% |
| `total` | 36.7% | 91.4% |
| all | 64.2% | 76.4% |
<!-- /exact -->

### Is the source region right?

Right means that the centre of the box is inside the true box and the overlap (IoU) is at least 0.3.

<!-- region -->
| Box | Values | Right region | IoU at least 0.5 |
|---|---:|---:|---:|
| final box | 1612 | 94.4% | 86.5% |
| model box | 1612 | 75.9% | 64.0% |
| rules box | 1250 | 90.1% | 89.0% |
| accepted, final box | 1227 | 96.3% | 87.1% |
<!-- /region -->

### The hard reasons

<!-- blocks -->
| Hard reason | Fields sent to a person | Really wrong or contradictory |
|---|---:|---:|
| tax code closer to the buyer | 7 | 1 |
| amount in words differs | 6 | 5 |
| two invoice numbers | 8 | 7 |
| amounts do not add up | 48 | 33 |
| the model found nothing | 12 | 0 |
| illegal format | 60 | 60 |
<!-- /blocks -->

### Accepted and wrong

<!-- errors -->
| Page | Field | Accepted | Right | Page kind | Quality |
|---|---:|---:|---:|---:|---:|
| landscape-0-06 | `invoice_no` | HD-526007 | None | missing | mix |
| landscape-1-04 | `invoice_no` | 0008700 | 00008700 | normal | clean |
| landscape-2-11 | `invoice_no` | HD-721976 | None | missing | clean |
| side_panel-0-05 | `total` | 17.442.600 | none is right | contradiction: words | tilt |
| side_panel-1-03 | `total` | 17.355.600 | none is right | contradiction: words | blur |
| side_panel-1-08 | `buyer_name` | Công ty Cổ phần Ốc Chạy Bến | công ty cổ phần ốc chạy bền | normal | mix |
| side_panel-2-04 | `buyer_name` | Người mua hàng: Phạm Ngọc Mẫu | phạm ngọc mẫu | normal | clean |
| side_panel-2-09 | `vat_amount` | 2,110,600 | None | missing | clean |
| transport-0-02 | `invoice_no` | VD470936445 | None | missing | contrast |
| transport-0-03 | `subtotal` | 18.162.900 | None | missing | contrast |
| transport-1-00 | `seller_name` | Công ty Cổ phần Mèo Đội | công ty cổ phần mèo đội nón | normal | mix |
| transport-1-02 | `total` | 2.697.030 | none is right | contradiction: words | clean |
| transport-1-04 | `seller_name` | Công ty Cổ phần Cá Chạy | công ty cổ phần cá chạy bền | normal | tilt |
| transport-1-04 | `invoice_no` | VD846272614 | 0014827 | normal | tilt |
| transport-1-06 | `invoice_no` | VD548127803 | None | missing | shadow |
| transport-1-12 | `invoice_no` | VD053385078 | None | missing | clean |
| utility-2-03 | `vat_amount` | 354,340 | 354240 | normal | blur |
| utility-2-03 | `total` | 4,782,340 | 4782240 | normal | blur |
| utility-2-06 | `buyer_name` | PX171410207 | None | missing | mix |
| utility-2-10 | `buyer_name` | PX055949536 | None | missing | tilt |
| vat_classic-0-02 | `invoice_no` | 1C26TGD | None | missing | clean |
| vat_classic-0-13 | `buyer_name` | Câu lạc bộ Ốc Quên Chia Khóa | câu lạc bộ ốc quên chìa khóa | contradiction: words | blur |
| vat_classic-0-13 | `total` | 8.573.775 | none is right | contradiction: words | blur |
| vat_classic-2-03 | `subtotal` | 156.367.800 | None | missing | clean |
<!-- /errors -->

### Choice of the model, on development pages

<!-- models -->
| Model | Exact match | Names | Amounts | Seconds per page |
|---|---:|---:|---:|---:|
| 2b-q8 | 75.0% | 32.1% | 84.7% | 4.6 |
| 4b-q4 | 78.0% | 40.1% | 87.8% | 6.7 |
<!-- /models -->

### Time and memory

RTX 4060 laptop GPU (8 GB), llama.cpp b13815 with CUDA, WSL2. The GPU was not shared during a run; other CPU work was
going on.

<!-- cost -->
| Step | Median | 95th percentile |
|---|---:|---:|
| Vision model, seconds per page | 6.5 | 7.0 |
| OCR on one CPU core, seconds per page (8 at a time) | 2.8 | 4.8 |
| GPU memory used by the model, MB | 4395 | 4401 (highest) |
<!-- /cost -->

llama-server used about 2.2 GB of RAM. Its default prompt cache would add up to 8 GB, so docdefer turns it off.

## 5. Public reference point: CORD-v2

<!-- cordtext -->
The set has 100 real photos of Indonesian receipts. After leaving out 11 labels, we scored 289 amount slots on 99 photos. With nothing changed, docdefer accepted 22.8% of the scored slots and 13.6% of those were wrong (9 of 66). In all of these errors the receipt has no such field and the tool returned another amount, usually the total as the amount before tax; no accepted value was wrong when the field exists. The model also returned nothing for 115 of 192 labelled amounts. **The threshold does not travel to another country and a real camera.**
<!-- /cordtext -->

<!-- cord -->
| Method | Fields accepted | Error among accepted | 95% interval | Wrong |
|---|---:|---:|---:|---:|
| OCR and rules, accept everything found | 0% | – | – | accepts nothing |
| OCR and rules, threshold on OCR confidence | 0% | – | – | accepts nothing |
| Vision model, accept everything found | 31.5% | 17.6% | 8.6 to 28.2 | 16 of 91 |
| Vision model, threshold on its own probability | 0% | – | – | accepts nothing |
| **docdefer** | 22.8% | 13.6% | 5.6 to 23.2 | 9 of 66 |
| docdefer, plain threshold (2.5% coverage steps) | 22.8% | 13.6% | 5.6 to 23.2 | 9 of 66 |
<!-- /cord -->

The label rules know only Vietnamese words, so the first two rows accept nothing. We looked at the pictures of the
accepted errors: these receipts print one total and no amount before tax.

## 6. What did not work

<!-- failed -->
- **Missing fields.** 11 of the 24 accepted errors are on pages where a field is missing. The model then takes a neighbour, such as a waybill or contract number. OCR reads the same number and agrees, because the number is really there.
- **The model's own probability.** On the calibration pages even the strictest step accepted 676 fields with 37 errors (5.5%), so no threshold on it reached 2%.
- **Names.** The model copied only 35.2% of the names exactly. 231 of 269 wrong names differ only in Vietnamese marks. docdefer sends 70.5% of the names to a person.
- **Amounts in words.** 4 of 9 pages where the words and the figures differ were not noticed, because OCR could not read the words well enough.
- **A 1% target.** The threshold for 1% gave 1.6% on the new families.
- **Two invoice numbers.** On the calibration pages 42 of 50 such alarms were false. They cost time, not correctness.
- **Labels copied with the value.** 58 of 60 illegal values were a label and the value together, such as "MST: 0312…". They go to a person although the digits may be right.
<!-- /failed -->

## 7. Reading the result with care

- **Is the 2% kept?** On this test, yes for the single number, not for the whole interval. A repeat with other layouts
  could land above 2%.
- **No guarantee.** The rule on the calibration pages is a careful one, but it assumes that new templates come from the
  same source. Four calibration families, five test families and one author do not support more than "this is what
  happened here".
- **The careful and the plain rule chose the same threshold on the grid** at 2%. The search over all calibration
  cutoffs was added after publication.
- **Not the same pages, not the same difficulty.** The error on the test families is about twice the error on the
  calibration families. New layouts are harder, which is the reason for splitting by family.
- **Synthetic pages are easier than real ones.** CORD-v2 above gives a first idea of the gap.
- **The baseline is simple on purpose.** Better OCR for Vietnamese or more rules would raise it. Its rules were written for
  common labels, not for the special wording of the transport and electricity layouts.
- The probability of a value is stored with four decimals of its logarithm, so many values tie at 100%. Section 8 looks
  at whether finer numbers would have helped.

## 8. Side check: is it only rounding?

Partly. This check was made after the test part had been read. It uses development pages only and changed no weight and
no threshold.

<!-- precisetext -->
The stored probabilities are rounded, which ties many fields at 100% and hurts this baseline. On 126 development pages we asked again and kept every digit. The surest 153 of 990 values then had 1.3% errors instead of 4.9% among the 552 tied ones, but the surest 270 already had 3.7%. So exact probabilities might let this baseline accept a small share of the fields, not nothing.
<!-- /precisetext -->

<!-- precise -->
| Wrong among | Four decimals, as stored | Every digit |
|---|---:|---:|
| surest 10% | 27 of 552 (4.9%) | 2 of 153 (1.3%) |
| surest 20% | 27 of 552 (4.9%) | 10 of 270 (3.7%) |
| surest 30% | 27 of 552 (4.9%) | 14 of 323 (4.3%) |
| surest 40% | 27 of 552 (4.9%) | 18 of 398 (4.5%) |
| surest 50% | 27 of 552 (4.9%) | 24 of 496 (4.8%) |
| fields at exactly 100% | 552 | 153 |
<!-- /precise -->

A row counts every field that ties with the last one, as a threshold would, so the four-decimal column cannot go below
its tied group. The main tables keep the rounded baseline, because the calibration and test answers were stored that way.
