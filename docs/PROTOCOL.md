# Protocol, written before any result

Date: 30 December 2026. This file is committed before the first page is read by any model or by OCR.
Changes after that are listed at the end, with the reason, and are never hidden in the text above them.

## Question

On invoice layouts that the system has never seen, how many fields can it accept by itself while the error among
accepted fields stays below a chosen level?

## Data

- **Document type:** Vietnamese invoices, one page. All are synthetic, with invented companies and people. Tax codes
  have the right length and a wrong check digit, so they cannot belong to a real company. Every page says that it is
  simulated.
- **Fields (8):** `seller_name`, `seller_tax_id`, `invoice_no`, `invoice_date`, `buyer_name`, `subtotal` (before VAT, after
  discount), `vat_amount`, `total` (including VAT, before any deposit is taken off).
- **Layouts:** 12 families. Each has its own page skeleton, written by hand. Each family has 3 templates that change
  fonts, label wording, number format, colours and the order of some blocks. So there are 36 templates.
- **Split by family, never by page:** 3 families for development, 4 for calibration, 5 for the final test. The draw is
  in `bench/split.py`, with a fixed seed.
- **Pages:** 14 per template: 126 development, 168 calibration, 210 test. That is 1,008, 1,344 and 1,680 fields.
- **Image quality:** 40% clean; 12.5% each blur, tilt, shadow and low contrast; 10% a mix of all with JPEG noise.
- **Content:** 70% normal; 15% with one or two fields missing from the page; 15% with a contradiction. The three kinds
  of contradiction are: the sum does not add up (affects `subtotal`, `vat_amount`, `total`), the amount in words
  differs from the figures (affects `total`), the invoice number is printed twice with different values (affects
  `invoice_no`).

## What each part is for

- **Development:** the prompt, the rules, the choice between models, and the weights of the confidence score.
- **Calibration:** only the acceptance threshold.
- **Test:** read once, after the code and the threshold are committed. If something must run again, this file says why.

## Models

Candidates: Qwen3-VL-4B-Instruct (Q4_K_M) and Qwen3-VL-2B-Instruct (Q8_0), both official GGUF files, run by llama.cpp
with greedy decoding. The one with the higher exact match on **development** pages is used; within one point the
smaller one is used.

## When is a field right?

- Money: the same whole number of dong. Date: the same day. Tax code: the same digits. Invoice number: the same
  characters without spaces, leading zeros kept. Names: the same characters, Vietnamese marks included, ignoring case,
  repeated spaces and punctuation at the ends.
- A field that is missing from the page is right only if the system returns nothing.
- A field touched by a contradiction has no right value: **accepting it always counts as an error**.

## The tool under test

For each field the model gives a value and a box. Independent evidence: the model's token probabilities, whether
Tesseract reads the same text on the page and in that box, whether simple OCR rules find the same value, whether the
format is legal, whether the amounts add up.

- **Always to a person:** nothing found, illegal format, amounts that do not add up, a contradiction that was detected.
- **Otherwise:** a logistic score, fitted on development pages, must reach the threshold.

**Threshold rule (main).** Go from strict to loose over a fixed grid of calibration coverage (from 20% up, in steps of
2.5% of all fields). Continue while both hold: (a) the one-sided 90% Clopper-Pearson upper bound of the error among
accepted fields is at most the target; (b) the one-sided 90% t bound of the mean over **templates** of
(errors - target x accepted) is at most 0. Stop at the first failure and keep the last good threshold. If the first
step fails, accept nothing.

Target error: **2% (main)**; 1% and 5% are also reported.

## Comparisons

1. OCR and rules, accept every value found.
2. OCR and rules, with a threshold on the OCR confidence, chosen by the same rule.
3. Vision model, accept every value found.
4. Vision model, with a threshold on its own probability only, chosen by the same rule.
5. docdefer, as above.
6. docdefer with a plain threshold (largest coverage with calibration error at most the target), to see what the
   careful rule costs or saves.

## Measures

- Exact match per field.
- Error among accepted fields, and share of fields sent to a person. 95% intervals from 10,000 resamples of whole
  **templates**, and the numbers for each test family separately.
- Source region: right if the centre of the box lies inside the true box and the overlap (IoU) is at least 0.3. IoU of at
  least 0.5 is reported as well. If a value is printed in more than one place, any of them counts.
- Time and VRAM per page, on an RTX 4060 laptop GPU with 8 GB.
- Everything split by image quality, by kind of content and by field.

## Main number

Error among accepted fields and share accepted, on the five test families, at the 2% target.
**The tool fails its own goal if the test error is above 2%**, and the README must then say so in its first lines.

## Is there a guarantee?

No, not for a new layout. The threshold rule would give a statement of the kind "with 90% confidence" only if new
templates came from the same source as the calibration templates. Ours are 12 templates from 4 hand-written families, so
they are not a random sample of the invoices of the world. The test measures what happens on new families; it does not
prove what happens on yours. The steps also share data and the t bound is approximate with 12 templates.

## Public reference point

CORD-v2 (CC BY 4.0), test part: 100 photos of Indonesian receipts. The same threshold is applied without any change to
the fields that both sets have (`subtotal`, `vat_amount`, `total`). The language, the country and the camera are all
new, so this shows how far the threshold travels. It is not used to tune anything.

## Known weakness from the start

Synthetic pages are easier than real ones: no handwriting, stamps, folds or odd scans. The same person wrote the
layouts and the rules. The numbers are expected to be better than on real invoices.

## Changes after the first run

1. **Answer format, development only.** After four development pages the answer was changed from JSON with a schema to one
   line of JSON with a grammar, to need fewer tokens. The first form of that grammar had no spaces, and the model then
   answered null for almost every field. Three forms were tried on three development pages and the one with normal
   spaces was kept. All earlier answers were thrown away.
2. **Server memory, development only.** llama-server kept up to 8 GB of old prompts in RAM. The cache is now off
   (`--cache-ram 0`). The 27 development pages read before that were thrown away and read again, so no timing mixes the
   two settings.
3. **Decisions made on development pages.** The 4B model was chosen (77.8% against 75.0% exact match, contradicted fields counted as wrong). Pages 1.4 times larger
   did not help on 14 pages (names 43% against 46%), so the size stays. One hard reason was added to the list above: a
   tax code that stands closer to the buyer than to the seller goes to a person.
4. **Two bugs, fixed after the calibration run and before the test part was opened.** The model sometimes writes the word
   "null" as a text; it now counts as nothing found (seen on 12 development fields). The box from OCR could include the
   label beside the value; it now starts and ends at the value (seen on development boxes). The threshold was then
   chosen again with the same rule. On the calibration part we also saw that most "two invoice numbers" alarms were
   false. That was **not** changed, because calibration pages may only set the threshold.
5. **A side check, made after the test part was read.** Rounded probabilities create ties at 100%, which is unfair to the
   baseline that uses only the probability. `bench/precise.py` measures this on development pages. No weight, threshold
   or main table changed. The test part was evaluated once.
6. **2 January 2027, correction after publication.**
   - The published plain threshold used 2.5% coverage steps. At the 2% target it accepted 73.9% of test fields with
     1.9% error (24 of 1242). Searching all calibration cutoffs gave 74.6% coverage and 2.6% error (32 of 1254).
   - OCR text for the test pages was produced and committed in `418b574`, before calibration. Git shows no test
     scores before the final freeze in `b41d9f3`. The first test scores are in `94fa736`.
   - The CORD set had 100 photos. We scored 289 amount slots on 99 photos and left out 11 labels.
